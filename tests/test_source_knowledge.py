import unittest

from agent.source_knowledge import build_source_index, search_sources


class SourceKnowledgeTests(unittest.TestCase):
    def test_integrated_source_counts(self):
        records = build_source_index()
        transcript_count = sum(r["source_type"] == "transcript" for r in records)
        video_card_count = sum(r["source_type"] == "video_research_card" for r in records)
        self.assertEqual(transcript_count, 29)
        self.assertEqual(video_card_count, 40)

    def test_source_search_returns_citations_to_local_files(self):
        results = search_sources("liquidity sweep", limit=5)
        self.assertGreater(len(results), 0)
        self.assertTrue(all(r["source_path"].startswith("knowledge/source_material/") for r in results))
        self.assertTrue(all("snippet" in r for r in results))


if __name__ == "__main__":
    unittest.main()
