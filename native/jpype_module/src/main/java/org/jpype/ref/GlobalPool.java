/* ****************************************************************************
  Licensed under the Apache License, Version 2.0 (the "License");
  you may not use this file except in compliance with the License.
  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

  Unless required by applicable law or agreed to in writing, software
  distributed under the License is distributed on an "AS IS" BASIS,
  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
  See the License for the specific language governing permissions and
  limitations under the License.

  See NOTICE file for details.
**************************************************************************** */
package org.jpype.ref;

import java.lang.invoke.MethodHandles;
import java.lang.invoke.VarHandle;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.logging.Level;
import java.util.logging.Logger;

/**
 * Per-interpreter pool of Java object references, addressed by opaque long
 * handles instead of held directly by native code.
 *
 * <p>
 * Native (C++) type wrappers (JPClass, JPMethod, JPField, ...) hold one of
 * these handles instead of a raw JNI global reference.
 * Ordinary Java reachability from this pool's own array keeps the object
 * alive, so no {@code NewGlobalRef}/{@code DeleteGlobalRef} is needed for
 * them at all - the object is just a normal Java reference for as long as
 * this pool holds it.</p>
 *
 * <p>
 * Each pool puts its own 8-bit prefix - assigned once, at construction,
 * from the static counter below, and recorded in the static registry - into
 * every handle it mints. {@link #tryRelease} is a static, pool-agnostic
 * entry point that routes purely off that prefix - the one case that
 * needs it is native code (a C++ destructor) releasing a handle with no
 * other live context in hand.</p>
 *
 * <p>
 * A handle is prefix(8) | code(24) | index(32).  The code is the pool's
 * 24 bits to guard its handles: each pool runs its own full-period 24-bit
 * sequence, starting from a hash of its owning interpreter's context and
 * of how many pools came before it (a closed context's address is often
 * reused by the next), and
 * every {@link #add} takes the next value and records it in the slot.
 * {@link #get} and {@link #tryRelease} only act on a handle whose code
 * matches its slot's, so a handle that was already released names nothing,
 * whether its slot has since been reused or its prefix now belongs to a
 * later pool (prefixes are reused once their pool closes).  A stale handle
 * gets through only when the codes happen to agree, about 1 in 16 million.
 * Each handle is meant to be released exactly once, by its owner's
 * destructor; the code catches a mistake.</p>
 *
 * <p>
 * Storage is 64-slot blocks with a {@code long} occupancy bitmask per
 * block (O(1) free-slot search via {@code Long.numberOfTrailingZeros}),
 * and reads ({@link #get}) use {@code VarHandle} acquire/release instead of
 * a lock - only structural mutation ({@link #add}/{@link #remove}) needs
 * to synchronize. This block/bitmask design scales far better under
 * concurrent {@link #get} - the hottest path, since it is called from JNI
 * on effectively every native-to-Java handle resolution - than a naive
 * fully-synchronized list-based allocator would. The prefix/registry
 * contract above is independent of that allocator choice: per-interpreter
 * pool identity is a correct requirement regardless of how slots
 * themselves are allocated.</p>
 */
public final class GlobalPool
{

  static final int BLOCK_SIZE = 64;
  static final int BLOCK_SHIFT = 6;
  static final int BLOCK_MASK = 0x3F;

  // A handle is prefix(8) | code(24) | index(32).
  private static final int PREFIX_SHIFT = 56;
  private static final int CODE_SHIFT = 32;
  private static final long INDEX_MASK = 0xFFFFFFFFL;
  private static final int CODE_MASK = 0xFFFFFF;
  private static final long PREFIX_MASK = 0xFFL;
  // Full-period linear congruential sequence modulo 2^24 (c odd, a - 1 a
  // multiple of 4), the same one org.j2ni.utility.J2Random24 uses.
  private static final int CODE_MULTIPLIER = 1664525 * 4 + 1;
  private static final int CODE_INCREMENT = 1013904223;

  private static final VarHandle AH = MethodHandles.arrayElementVarHandle(Object[].class);
  private static final VarHandle GH = MethodHandles.arrayElementVarHandle(int[].class);
  private static final Logger LOGGER = Logger.getLogger(GlobalPool.class.getName());

  private static final AtomicInteger NEXT_PREFIX = new AtomicInteger(1);
  private static final java.util.concurrent.atomic.AtomicLong POOLS_CREATED = new java.util.concurrent.atomic.AtomicLong();
  private static final Map<Integer, GlobalPool> REGISTRY = new ConcurrentHashMap<>();

  private final int prefix;
  // The last code issued; guarded by this pool's lock.
  private int code;

  // volatile so a growing array (see realloc) is safely published to
  // concurrent lock-free readers in get() without them needing a lock.
  private volatile Object[][] slots;
  // Each slot's code, in blocks parallel to slots.  Published before slots,
  // so a reader that sees a block in slots also sees its codes.
  private volatile int[][] codes;
  private long[] occupied;
  private int blockCount = 1;
  private int currentBlock = 0;

  /**
   * Constructs a new pool with no real owning interpreter - for tests
   * only. Production pools should use {@link #GlobalPool(long)} so the
   * codes start from the owning interpreter's identity.
   */
  public GlobalPool()
  {
    this(ThreadLocalRandom.current().nextLong());
  }

  /**
   * Constructs a new pool and registers it under a freshly-assigned
   * prefix, unique among currently-registered pools.
   *
   * @param contextAddress The owning interpreter's native context
   * pointer, hashed with a count of pools to start this pool's sequence of codes (see class
   * Javadoc).
   */
  public GlobalPool(long contextAddress)
  {
    this(contextAddress, true);
  }

  /**
   * Package-private test hook: constructs a pool that is only registered
   * when {@code register} is true, so tests can mint pools with arbitrary
   * prefixes without displacing a live interpreter's registry entry.
   */
  GlobalPool(long contextAddress, boolean register)
  {
    this.code = (int) mixSeed(contextAddress
            ^ POOLS_CREATED.getAndIncrement() * 0x9E3779B97F4A7C15L) & CODE_MASK;
    codes = new int[1][];
    codes[0] = new int[BLOCK_SIZE];
    slots = new Object[1][];
    slots[0] = new Object[BLOCK_SIZE];
    occupied = new long[1];
    this.prefix = register ? registerPrefix(this) : nextPrefix();
  }

  /**
   * Registers pool under the next free prefix.  The prefixes wrap after
   * 255 pools; any still held by a pool that hasn't been closed is
   * skipped rather than displaced.
   */
  private static int registerPrefix(GlobalPool pool)
  {
    for (int tries = 0; tries <= PREFIX_MASK; tries++)
    {
      int candidate = nextPrefix();
      if (REGISTRY.putIfAbsent(candidate, pool) == null)
        return candidate;
    }
    throw new IllegalStateException("Too many interpreters open");
  }

  private static int nextPrefix()
  {
    int id = NEXT_PREFIX.getAndIncrement() & (int) PREFIX_MASK;
    // 0 is reserved - never a valid prefix - so skip it on wraparound.
    if (id == 0)
      id = NEXT_PREFIX.getAndIncrement() & (int) PREFIX_MASK;
    return id;
  }

  /**
   * Removes this pool from the static registry and drops every slot.
   *
   * <p>
   * Called once, from the owning interpreter's own shutdown. After this,
   * {@link #tryRelease} for any handle this pool ever minted safely
   * no-ops instead of touching a dead pool, and {@link #get} likewise
   * returns {@code null}.</p>
   */
  public synchronized void close()
  {
    // Only this pool's entry: once closed, its prefix may belong to another.
    REGISTRY.remove(prefix, this);
    slots = new Object[0][];
    codes = new int[0][];
    occupied = new long[0];
    blockCount = 0;
    currentBlock = 0;
  }

  /**
   * Stores obj and returns a self-checking handle for it.
   *
   * <p>
   * {@code null} is special-cased to the handle {@code 0} without
   * allocating a slot - this lets native code test "is this Java value
   * null" as a cheap {@code == 0} on the handle itself, with no pool
   * lookup/JNI call required (see JPValue::isJavaNull in jp_value.h).</p>
   *
   * @param obj The object to hold a reference to.
   * @return The handle, suitable for {@link #get}/{@link #tryRelease}.
   */
  public synchronized long add(Object obj)
  {
    if (obj == null)
      return 0L;
    if (blockCount == 0 || slots[currentBlock] == null || occupied[currentBlock] == -1L)
      findAvailableBlock();
    int pos = Long.numberOfTrailingZeros(~occupied[currentBlock]);
    code = (CODE_MULTIPLIER * code + CODE_INCREMENT) & CODE_MASK;
    GH.setRelease(codes[currentBlock], pos, code);
    AH.setRelease(slots[currentBlock], pos, obj);
    occupied[currentBlock] |= (1L << pos);
    int index = (currentBlock << BLOCK_SHIFT) | pos;
    return encode(prefix, code, index);
  }

  /**
   * Resolves handle back to the object it names. Lock-free: reads
   * {@code slots} via volatile-array publication and {@code VarHandle}
   * acquire, taking no lock, so concurrent {@link #get} calls never
   * contend with each other or with {@link #add}/{@link #remove}.
   *
   * @param handle A handle previously returned by {@link #add}.
   * @return The object, or {@code null} if handle doesn't belong to this
   * pool or names a currently-empty slot.
   */
  public Object get(long handle)
  {
    if (decodePrefix(handle) != prefix)
    {
      return null;
    }
    int index = decodeIndex(handle);
    int blockIdx = index >>> BLOCK_SHIFT;
    int elementIdx = index & BLOCK_MASK;

    Object[][] localSlots = this.slots;
    if (blockIdx < 0 || blockIdx >= localSlots.length)
    {
      return null;
    }
    Object[] block = localSlots[blockIdx];
    if (block == null)
    {
      return null;
    }
    Object obj = AH.getAcquire(block, elementIdx);
    // Read after the object: add() stores a slot's code before its object.
    int[][] localCodes = this.codes;
    if (blockIdx >= localCodes.length)
      return null;
    int[] codeBlock = localCodes[blockIdx];
    if (codeBlock == null
            || (int) GH.getAcquire(codeBlock, elementIdx) != decodeCode(handle))
      return null;
    return obj;
  }

  /** Package-private test hook - not part of the public contract. */
  synchronized int blockCountForTest()
  {
    return blockCount;
  }

  /** Package-private test hook - not part of the public contract. */
  int prefixForTest()
  {
    return prefix;
  }


  /**
   * Package-private test hook: registers this pool only if no other pool
   * currently holds its prefix.
   *
   * @return true if this pool is now registered under its prefix.
   */
  boolean registerIfAbsentForTest()
  {
    GlobalPool existing = REGISTRY.putIfAbsent(prefix, this);
    return existing == null || existing == this;
  }

  /**
   * Package-private test hook: unregisters this pool, leaving the slot
   * untouched if a different pool holds its prefix.
   */
  void unregisterForTest()
  {
    REGISTRY.remove(prefix, this);
  }

  /** Package-private test hook - not part of the public contract. */
  boolean isRegisteredForTest()
  {
    return REGISTRY.get(prefix) == this;
  }

  /** Package-private test hook - not part of the public contract. */
  static int nextPrefixForTest()
  {
    return NEXT_PREFIX.get();
  }

  /** Package-private test hook - not part of the public contract. */
  static void setNextPrefixForTest(int next)
  {
    NEXT_PREFIX.set(next);
  }

  private synchronized void remove(long handle)
  {
    int index = decodeIndex(handle);
    int blockIdx = index >>> BLOCK_SHIFT;
    int elementIdx = index & BLOCK_MASK;
    if (blockIdx < 0 || blockIdx >= blockCount || slots[blockIdx] == null)
    {
      return;
    }
    if (codes[blockIdx][elementIdx] != decodeCode(handle) || (occupied[blockIdx] & (1L << elementIdx)) == 0)
    {
      LOGGER.log(Level.WARNING, "GlobalPool: handle 0x{0} does not name a live object "
              + "(already released, or from a closed pool); ignored.",
              Long.toHexString(handle));
      return;
    }
    AH.setRelease(slots[blockIdx], elementIdx, null);
    occupied[blockIdx] &= ~(1L << elementIdx);
    currentBlock = Math.min(currentBlock, blockIdx);
  }

  private void findAvailableBlock()
  {
    for (int i = 0; i < blockCount; i++)
      if (occupied[i] != -1L)
      {
        currentBlock = i;
        return;
      }
    allocateNewBlock();
  }

  private void allocateNewBlock()
  {
    if (((long) (blockCount + 1) << BLOCK_SHIFT) > INDEX_MASK + 1)
      throw new IllegalStateException("GlobalPool is full");
    if (blockCount >= slots.length)
      realloc(Math.max(1, slots.length * 2));
    codes[blockCount] = new int[BLOCK_SIZE];
    slots[blockCount] = new Object[BLOCK_SIZE];
    occupied[blockCount] = 0L;
    currentBlock = blockCount;
    blockCount++;
  }

  private void realloc(int newSize)
  {
    Object[][] newSlots = new Object[newSize][];
    System.arraycopy(slots, 0, newSlots, 0, slots.length);
    long[] newOccupied = new long[newSize];
    System.arraycopy(occupied, 0, newOccupied, 0, occupied.length);
    int[][] newCodes = new int[newSize][];
    System.arraycopy(codes, 0, newCodes, 0, codes.length);
    this.codes = newCodes;
    // Volatile write publishes the new array to concurrent lock-free
    // readers in get() - occupied is only ever touched under the lock, so
    // it doesn't need volatile.
    this.occupied = newOccupied;
    this.slots = newSlots;
  }

  /**
   * Releases a handle, regardless of which pool minted it - the one entry
   * point callable from anywhere (e.g. a C++ destructor with no other
   * live context in hand). Decodes handle's prefix, routes to that pool
   * if it's still registered, and safely no-ops if that interpreter has
   * already torn down.
   *
   * <p>
   * A handle whose code does not match its slot - already released, or
   * minted by a closed pool whose prefix was reused - is logged and
   * ignored (see class Javadoc).</p>
   *
   * @param handle A handle previously returned by some pool's
   * {@link #add}.
   */
  public static void tryRelease(long handle)
  {
    GlobalPool pool = REGISTRY.get(decodePrefix(handle));
    if (pool == null)
    {
      return;
    }
    pool.remove(handle);
  }

  private static long encode(int prefix, int code, int index)
  {
    return ((prefix & PREFIX_MASK) << PREFIX_SHIFT)
            | ((long) (code & CODE_MASK) << CODE_SHIFT)
            | (index & INDEX_MASK);
  }

  private static int decodeCode(long handle)
  {
    return (int) (handle >>> CODE_SHIFT) & CODE_MASK;
  }

  private static int decodePrefix(long handle)
  {
    return (int) ((handle >>> PREFIX_SHIFT) & PREFIX_MASK);
  }

  private static int decodeIndex(long handle)
  {
    return (int) (handle & INDEX_MASK);
  }

  /**
   * MurmurHash3-style 64-bit finalizer, used to spread a raw context
   * pointer across all bits before masking down to the 24 a pool's codes
   * start from - a plain {@code Long.hashCode} would leave the low bits of
   * a sequential/aligned pointer largely unchanged, which is exactly the
   * part {@link #CODE_MASK} keeps.
   */
  private static long mixSeed(long x)
  {
    x ^= x >>> 33;
    x *= 0xff51afd7ed558ccdL;
    x ^= x >>> 33;
    x *= 0xc4ceb9fe1a85ec55L;
    x ^= x >>> 33;
    return x;
  }
}
