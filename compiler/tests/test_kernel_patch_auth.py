"""patch 鉴权（ADR-010 §2.1 的条件化写集 + patch 协议 §3 的 op 寻址）。

⚠️ 「不通过 ⇒ 抛违规」是本模块存在的理由（ADR-011 §1 的白名单模块）⇒ 反例自检必须
证明检查器能报出违规。

用法：``python3 -m unittest discover -s compiler/tests -p "test_kernel_patch_auth.py"``
"""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
# 把 `compiler/kernel` 注册成可导入包（**不**用 sys.path 注入：AC2(i) 禁它）
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.errors import PatchNotAuthorized  # noqa: E402
from kernel.patch_auth import authorize, path_template  # noqa: E402

READ_ALLOWLIST = ROOT / "compiler" / "domains" / "design" / "role_read_allowlist.json"

ARCH_OP = {"node_type": "CHOICE", "field": "options[O-002].difference"}


class PathTemplateTest(unittest.TestCase):
    def test_option_scoped_field_becomes_template(self):
        self.assertEqual("options[].difference", path_template("options[O-002].difference"))

    def test_whole_array_has_no_template_expansion(self):
        self.assertEqual("options", path_template("options"))


class PatchAuthTest(unittest.TestCase):
    def test_option_scoped_difference_is_allowed(self):
        """op 寻址：按**去下标的路径模板**匹配 allowlist。"""
        verdict = authorize("kernel", dict(ARCH_OP), arch_choice=True)
        self.assertTrue(verdict["allowed"])
        self.assertEqual("options[].difference", verdict["template"])

    def test_whole_array_replacement_is_rejected(self):
        """整数组替换会触及未授权路径 ⇒ 拒。"""
        with self.assertRaises(PatchNotAuthorized):
            authorize("kernel", {"node_type": "CHOICE", "field": "options"}, arch_choice=True)

    def test_impact_is_not_granted(self):
        """D22：架构选型题的 `impact[]` 不授写权。"""
        with self.assertRaises(PatchNotAuthorized):
            authorize("kernel", {"node_type": "CHOICE", "field": "options[O-002].impact[]"}, arch_choice=True)

    def test_conditional_grant_requires_arch_choice(self):
        """条件化写集：非架构选型题 ⇒ 条件化写集不生效。"""
        with self.assertRaises(PatchNotAuthorized):
            authorize("kernel", dict(ARCH_OP), arch_choice=False)

    def test_kernel_only_fields_are_kernel_only(self):
        """`kernel_only_fields` 不授给别的写入者。"""
        op = {"node_type": "CHOICE", "field": "chosen"}
        self.assertTrue(authorize("kernel", dict(op), arch_choice=False)["allowed"])
        with self.assertRaises(PatchNotAuthorized):
            authorize("author", dict(op), arch_choice=False)

    def test_role_write_set_is_per_writer(self):
        """写集按角色分派：author 不得写 architect 的字段。"""
        op = {"node_type": "OPTION", "field": "costs"}
        self.assertTrue(authorize("architect", dict(op), arch_choice=False)["allowed"])
        with self.assertRaises(PatchNotAuthorized):
            authorize("author", dict(op), arch_choice=False)

    def test_read_allowlist_exists(self):
        """读集 allowlist 真源落地（此前仓内只有写集）。"""
        self.assertTrue(READ_ALLOWLIST.exists())

    def test_selfcheck_unauthorized_op_is_detected(self):
        """反向自检：检查器必须能报出违规（否则「全部授权」恒真）。"""
        with self.assertRaises(PatchNotAuthorized):
            authorize("kernel", {"node_type": "CHOICE", "field": "raw_requirement"}, arch_choice=True)


if __name__ == "__main__":
    unittest.main()
