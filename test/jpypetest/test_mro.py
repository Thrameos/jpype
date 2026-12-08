# *****************************************************************************
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
#
#   See NOTICE file for details.
#
# *****************************************************************************
from jpype.types import *
from jpype import java
import sys
import common
import jpype


# A Python member on an interface of a hierarchy with no C3 order.
@jpype.JImplementationFor("jpype.mro.ICombined2")
class _ICombined2Customizer:
    def fromPython(self):
        return "py2"


class MroTestCase(common.JPypeTestCase):
    def testMro(self):
        C = JClass('jpype.mro.C')

    def testMultipleInterfaces(self):
        j = JClass("jpype.mro.MultipleInterfaces")
        myinstance = j()

    def testMultipleInterfacesIsInstance(self):
        # Java allows interfaces in orders no C3 linearization satisfies.
        j = JClass("jpype.mro.MultipleInterfaces")
        obj = j()
        for name in ("IA", "IB", "ICombined1", "ICombined2"):
            iface = JClass("jpype.mro." + name)
            with self.subTest(name=name):
                self.assertTrue(issubclass(j, iface))
                self.assertIsInstance(obj, iface)

    def testMultipleInterfacesMembers(self):
        # Fields, default methods and Python members of every interface
        # are reachable.
        j = JClass("jpype.mro.MultipleInterfaces")
        obj = j()
        self.assertEqual(j.VALUE2, 2)
        self.assertEqual(obj.VALUE2, 2)
        self.assertEqual(obj.two(), 2)
        self.assertEqual(obj.fromPython(), "py2")
