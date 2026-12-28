from pathlib import Path

from tools.file_tools import save_uploaded_bytes


def test_save_uploaded_bytes_writes_csv(tmp_path):
  result = save_uploaded_bytes("data.csv", b"a,b\n1,2\n", str(tmp_path))
  assert result["success"] is True
  assert Path(result["file_path"]).read_bytes() == b"a,b\n1,2\n"


def test_save_uploaded_bytes_strips_path_traversal(tmp_path):
  result = save_uploaded_bytes("../../evil.csv", b"x\n1\n", str(tmp_path))
  assert result["success"] is True
  assert Path(result["file_path"]).parent == tmp_path


def test_save_uploaded_bytes_rejects_bad_type(tmp_path):
  result = save_uploaded_bytes("notes.txt", b"hello", str(tmp_path))
  assert result["success"] is False
  
