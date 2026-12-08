from analysis.graph_builder import is_generated_path


def test_generated_paths_are_ignored():
    assert is_generated_path("package-lock.json") is True
    assert is_generated_path("./package-lock.json") is True
    assert is_generated_path("frontend/node_modules/react/index.js") is True
    assert is_generated_path("dist/app.min.js") is True
    assert is_generated_path(".next/server/app.js") is True
    assert is_generated_path("coverage/lcov.info") is True


def test_real_source_files_are_kept():
    assert is_generated_path("docs/architecture.md") is False
    assert is_generated_path("setup.py") is False
    assert is_generated_path(".github/workflows/test.yml") is False
    assert is_generated_path("frontend/app/page.tsx") is False
