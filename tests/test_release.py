"""Exercise publication with GitHub's actual draft lookup behavior."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "notes_release", Path(__file__).resolve().parents[1] / "scripts" / "release.py"
)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
COMMIT = "a" * 40
TAG = "v2026.12.14-aaaaaaaaaaaa"
REPOSITORY = "example/notes"


def response(args, data=None, error=None):
    return subprocess.CompletedProcess(
        args, 1 if error else 0, "" if data is None else json.dumps(data), error or ""
    )


class ReleaseLookupTests(unittest.TestCase):
    def test_published_release_is_returned_directly(self):
        published = {"tag_name": TAG, "draft": False, "assets": []}
        with patch.object(release.subprocess, "run", return_value=response([], published)) as run:
            self.assertEqual(release.release_for_tag(REPOSITORY, TAG), published)
        self.assertEqual(run.call_count, 1)

    def test_draft_is_found_when_tag_endpoint_returns_404(self):
        draft = {"tag_name": TAG, "draft": True, "assets": []}
        results = [response([], error="gh: Not Found (HTTP 404)"), response([], [draft])]
        with patch.object(release.subprocess, "run", side_effect=results) as run:
            self.assertEqual(release.release_for_tag(REPOSITORY, TAG), draft)
        self.assertEqual(run.call_args_list[-1].args[0], [
            "gh", "api", f"repos/{REPOSITORY}/releases?per_page=100&page=1"
        ])

    def test_missing_release_requires_an_empty_draft_search(self):
        results = [response([], error="gh: Not Found (HTTP 404)"), response([], [])]
        with patch.object(release.subprocess, "run", side_effect=results):
            self.assertIsNone(release.release_for_tag(REPOSITORY, TAG))

    def test_draft_search_continues_to_next_page(self):
        draft = {"tag_name": TAG, "draft": True, "assets": []}
        first_page = [{"tag_name": f"other-{i}"} for i in range(100)]
        results = [response([], error="gh: Not Found (HTTP 404)"),
                   response([], first_page), response([], [draft])]
        with patch.object(release.subprocess, "run", side_effect=results) as run:
            self.assertEqual(release.release_for_tag(REPOSITORY, TAG), draft)
        self.assertTrue(run.call_args_list[-1].args[0][-1].endswith("page=2"))

    def test_authentication_failure_is_not_treated_as_missing_release(self):
        with patch.object(release.subprocess, "run", return_value=response(
            [], error="gh: Unauthorized (HTTP 401)"
        )) as run, self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            release.release_for_tag(REPOSITORY, TAG)
        self.assertEqual(run.call_count, 1)

    def test_draft_search_error_is_propagated(self):
        results = [response([], error="gh: Not Found (HTTP 404)"),
                   response([], error="gh: Forbidden (HTTP 403)")]
        with patch.object(release.subprocess, "run", side_effect=results), \
                self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            release.release_for_tag(REPOSITORY, TAG)


class PublishDraftTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="notes-publication-")
        self.addCleanup(self.temp.cleanup)
        self.dist = Path(self.temp.name)
        self.addCleanup(patch.stopall)
        patch.object(release, "DIST", self.dist).start()
        patch.dict(os.environ, {
            "GITHUB_REF": "refs/heads/main", "GITHUB_SHA": COMMIT,
            "GH_REPO": REPOSITORY, "GITHUB_STEP_SUMMARY": "",
        }).start()
        pdf = self.dist / release.PDF_NAME
        pdf.write_bytes(b"%PDF-1.4\nPublication test\n%%EOF\n")
        digest, size = release.pdf_digest(pdf)
        manifest = {
            "schema_version": 1, "commit": COMMIT, "tag_name": TAG,
            "source_date": "2026-12-14T21:00:00Z",
            "pdf": {"filename": release.PDF_NAME, "sha256": digest, "size_bytes": size},
        }
        (self.dist / release.MANIFEST_NAME).write_text(json.dumps(manifest), encoding="utf-8")
        self.assets = [{"name": name, "size": (self.dist / name).stat().st_size}
                       for name in (release.PDF_NAME, release.MANIFEST_NAME)]

    def simulate(self, resume=False, missing_after_upload=False, partial_upload=False):
        state = {"exists": resume, "uploaded": False, "published": False, "created": 0}

        def run(args, **kwargs):
            command = args[1:]
            if command == ["api", f"repos/{REPOSITORY}/git/ref/heads/main"]:
                return response(args, {"object": {"sha": COMMIT}})
            if command == ["api", f"repos/{REPOSITORY}/releases/tags/{TAG}"]:
                # A draft exists, but GitHub's tag endpoint still returns 404.
                return response(args, error="gh: Not Found (HTTP 404)")
            if command == ["api", f"repos/{REPOSITORY}/releases?per_page=100&page=1"]:
                if not state["exists"] or (missing_after_upload and state["uploaded"]):
                    return response(args, [])
                assets = self.assets[:1] if partial_upload else self.assets
                return response(args, [{"tag_name": TAG, "draft": True,
                                        "assets": assets if state["uploaded"] else []}])
            if command[:2] == ["release", "create"]:
                self.assertFalse(state["exists"], "A second draft must not be created")
                self.assertIn("--draft", command)
                state.update(exists=True, created=state["created"] + 1)
                return response(args)
            if command[:2] == ["release", "upload"]:
                self.assertTrue(state["exists"])
                state["uploaded"] = True
                return response(args)
            if command[:2] == ["release", "edit"]:
                self.assertTrue(state["uploaded"])
                self.assertIn("--draft=false", command)
                state["published"] = True
                return response(args)
            self.fail(f"Unexpected CLI command: {command}")

        with patch.object(release.subprocess, "run", side_effect=run), \
                contextlib.redirect_stdout(io.StringIO()):
            release.publish()
        return state

    def test_new_draft_is_uploaded_verified_and_published(self):
        state = self.simulate()
        self.assertTrue(state["published"])
        self.assertEqual(state["created"], 1)

    def test_failed_workflow_draft_is_resumed(self):
        state = self.simulate(resume=True)
        self.assertTrue(state["published"])
        self.assertEqual(state["created"], 0)

    def test_missing_draft_after_upload_has_a_clear_error(self):
        with self.assertRaisesRegex(RuntimeError, "draft release could not be found"):
            self.simulate(missing_after_upload=True)

    def test_partial_upload_is_not_published(self):
        with self.assertRaisesRegex(ValueError, "Incomplete release upload"):
            self.simulate(partial_upload=True)


if __name__ == "__main__":
    unittest.main()
