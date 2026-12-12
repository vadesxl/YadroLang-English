import unittest

from tools.check_candidate_pair import check_states


class PairStatusTests(unittest.TestCase):
    def test_only_the_latest_actions_result_at_the_expected_revision_counts(self):
        repo = "vadesxl/YadroLang-English"
        sha = "1" * 40

        def item(
            identifier,
            name,
            *,
            revision=sha,
            conclusion="success",
            status="completed",
            owner=repo,
        ):
            return {
                "id": identifier,
                "name": name,
                "head_sha": revision,
                "status": status,
                "conclusion": conclusion,
                "app": {"slug": "github-actions"},
                "url": f"https://api.github.com/repos/{owner}/check-runs/{identifier}",
            }

        runs = [
            item(1, "green"),
            item(2, "red"),
            item(3, "red", conclusion="failure"),
            item(4, "old", revision="2" * 40),
            item(5, "busy", status="queued"),
            item(6, "foreign", owner="vadesxl/YadroLang"),
        ]
        pages = [
            {"total_count": len(runs), "check_runs": part}
            for part in (runs[:2], runs[2:])
        ]
        expected = {
            "green": "success",
            "red": "failed",
            "old": "stale",
            "busy": "pending",
            "absent": "missing",
            "foreign": "missing",
        }
        self.assertEqual(expected, check_states(pages, repo, sha, expected))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            check_states(pages[:1], repo, sha, expected)
