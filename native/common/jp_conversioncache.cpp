/*****************************************************************************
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
 *****************************************************************************/
#include "jpype.h"
#include "jp_conversioncache.h"
#include <array>
#include <mutex>

namespace
{
constexpr uint64_t TYPE_MASK = 0x7;
constexpr int INDEX_SHIFT = 3;
constexpr uint64_t INDEX_MASK = 0xFF;
constexpr int TAG_SHIFT = 32;

// Conversions are static singletons; they are numbered here as they are
// first stored.  Entries are only ever added.
constexpr size_t MAX_CONVERSIONS = INDEX_MASK + 1;
std::array<JPConversion*, MAX_CONVERSIONS> s_Conversions{};
size_t s_ConversionCount = 0;
std::mutex s_ConversionLock;

// The conversion's number, or -1 when the table is full (not cached).
int conversionIndex(JPConversion* conversion)
{
	std::lock_guard<std::mutex> guard(s_ConversionLock);
	for (size_t i = 0; i < s_ConversionCount; ++i)
	{
		if (s_Conversions[i] == conversion)
			return (int) i;
	}
	if (s_ConversionCount == MAX_CONVERSIONS)
		return -1;
	s_Conversions[s_ConversionCount] = conversion;
	return (int) s_ConversionCount++;
}
} // namespace

bool JPConversionCache::lookup(PyTypeObject* key, uint32_t tag, JPConversion*& conversion, JPMatch::Type& type) const
{
	Entry entry = m_Slots[slot(key)].load(std::memory_order_acquire);
	if (entry.key != key || (uint32_t) (entry.packed >> TAG_SHIFT) != tag)
		return false;
	conversion = s_Conversions[(entry.packed >> INDEX_SHIFT) & INDEX_MASK];
	type = static_cast<JPMatch::Type>(entry.packed & TYPE_MASK);
	return true;
}

void JPConversionCache::store(PyTypeObject* key, uint32_t tag, JPConversion* conversion, JPMatch::Type type)
{
	int index = conversionIndex(conversion);
	if (index < 0)
		return;
	Entry entry;
	entry.key = key;
	entry.packed = ((uint64_t) tag << TAG_SHIFT)
			| ((uint64_t) index << INDEX_SHIFT)
			| ((uint64_t) type & TYPE_MASK);
	m_Slots[slot(key)].store(entry, std::memory_order_release);
}

void JPConversionCache::clear()
{
	Entry empty;
	empty.key = nullptr;
	empty.packed = 0;
	for (auto & s : m_Slots)
		s.store(empty, std::memory_order_relaxed);
}

// The type's version tag, which CPython changes whenever the type is
// modified and never gives two types; 0 when it has none, which is not
// cached (a cached result would outlive a change to the type, or pass to
// another type later allocated at the same address).
uint32_t JPPyTypeVersionTag(PyTypeObject *type)
{
	if (!PyType_HasFeature(type, Py_TPFLAGS_VALID_VERSION_TAG))
	{
#if PY_VERSION_HEX >= 0x030C0000
		if (!PyUnstable_Type_AssignVersionTag(type))
			return 0;
#else
		return 0;
#endif
	}
	return type->tp_version_tag;
}
