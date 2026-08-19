from src.report import save_report


def test_save_report_creates_file(tmp_path):
    path = save_report("My Test Report!", "Some **markdown** content.", out_dir=str(tmp_path))
    assert path.startswith(str(tmp_path))
    with open(path) as f:
        content = f.read()
    assert "# My Test Report!" in content
    assert "Some **markdown** content." in content


def test_save_report_slugifies_title(tmp_path):
    path = save_report("A Title With Spaces & Symbols!!", "body", out_dir=str(tmp_path))
    filename = path.split("/")[-1]
    assert " " not in filename
    assert "!" not in filename
