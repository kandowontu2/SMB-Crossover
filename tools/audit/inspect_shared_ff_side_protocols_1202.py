"""Reconstruct exact earlier checker text in memory and bind reused protocols.

No historical source tree/file copy is written. Existing top-level imports,
constants and initialization statements must match, as must every reused
function/class AST. The only removed declarations are later unused stages.
"""
import ast
from hashlib import sha256
from pathlib import Path

import check_shared_ff_side_transport_1202 as F

H=lambda data:sha256(data).hexdigest()


def cut(text,first,next_decl):
 start=text.index(first);end=text.index(next_decl,start)
 return text[:start]+text[end:]


def declarations(text):
 tree=ast.parse(text)
 return {node.name:ast.dump(node,include_attributes=False)for node in tree.body if isinstance(node,(ast.FunctionDef,ast.ClassDef))},\
  [ast.dump(node,include_attributes=False)for node in tree.body if not isinstance(node,(ast.FunctionDef,ast.ClassDef,ast.If))]


def qualify():
 current=Path(F.__file__).read_text();assert H(current.encode())=='168bf1b1fcb07a4748ced04260a36ae7ddc5f1f6ae620ec0222802ca83a8e8ee'
 old=cut(current,'def ingress_census(raw):','def peek(')
 old=cut(old,'def prefix_returns(raw):','def main():')
 for option in('census','interrupt-state-probe','prefix-returns'):
  old=old.replace(" p.add_argument('--"+option+"',action='store_true')\n",'')
 line=next(x for x in old.splitlines()if x.startswith(' result=prefix_returns('))
 old=old.replace(line," result=funding_abi(raw)if a.funding_only else callbacks(raw)if a.callbacks else main_pairs(raw,a.names,a.version)")
 old=old.replace("passed=result.get('passed',False)","passed=result['passed']")
 digest=H(old.encode())
 assert digest=='9d999aafd35a1d9e217ff0a8e590b53329b631346fda2c54e6d3ed4d03e2d930',digest
 a,atop=declarations(old);b,btop=declarations(current)
 assert atop==btop,'Top-level imports/constants/initialization drift'
 reused=('prototype','funding_abi','peek','reset','at_step','equal','observation','main_pairs','Capture','callbacks')
 for name in reused:assert a[name]==b[name],('Reused executed AST drift',name)
 return dict(passed=True,earlier_source_SHA256=digest,current_source_SHA256=H(current.encode()),
  earlier_source_reconstructed_in_memory_byte_exact=True,common_top_level_imports_constants_initialization_AST_exact=True,
  reused_function_class_AST_SHA256={name:H(b[name].encode())for name in reused},
  top_level_AST_SHA256=H('\n'.join(btop).encode()),
  additions_only_unused_stage_functions_and_CLI_selector=True,source_files_written=0,
  limits='Module/library source hashes and actual raw inputs are separately bound by the current-parent aggregate. Earlier wholeMain summaries are exploratory; fresh current-parent wholeMain rows are required.')
