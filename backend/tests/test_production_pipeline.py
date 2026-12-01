import unittest
from production_pipeline import make_pipeline, worker_coverage

class ProductionPipelineTests(unittest.TestCase):
    def test_single_job_contains_all_production_stages(self):
        plan = make_pipeline(20)
        self.assertEqual(plan["mode"], "single_integrated_production")
        self.assertEqual(plan["target_minutes"], 20)
        self.assertEqual(len(plan["stages"]), 11)
        self.assertEqual(plan["planning_clip_count_at_5_seconds"], 240)

    def test_missing_workers_are_reported(self):
        coverage = worker_coverage({})
        self.assertIn("video", coverage["missing_capabilities"])
        self.assertIn("editor", coverage["missing_capabilities"])

    def test_all_stage_capabilities_satisfy_coverage(self):
        workers = {"stage-worker": {"capabilities": [
            "director", "continuity", "image", "video", "audio",
            "lipsync", "editor", "quality"]}}
        self.assertEqual(worker_coverage(workers)["missing_capabilities"], [])

    def test_single_local_full_film_engine_satisfies_coverage(self):
        workers = {"local-engine": {"capabilities": ["full_film"]}}
        coverage = worker_coverage(workers)
        self.assertEqual(coverage["missing_capabilities"], [])
        self.assertIn("full_film", coverage["available_capabilities"])

if __name__ == "__main__":
    unittest.main()
