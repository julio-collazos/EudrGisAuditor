"""Exercise the same HTTP upload/report/download routes as the browser."""
import io
import json
import os
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from werkzeug.test import Client
from werkzeug.wrappers import Response


class WebWorkflow(unittest.TestCase):
    def test_upload_and_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["UPLOAD_FOLDER"] = tmp
            from app.main import app
            app.config["UPLOAD_FOLDER"] = tmp
            client = Client(app, Response)
            self.assertEqual(client.get("/").status_code, 200)
            payload = {"type":"FeatureCollection","features":[
                {"type":"Feature","properties":{},"geometry":
                 {"type":"Polygon","coordinates":[[[0,0],[0.0015,0],[0.003,0],[0.003,0.003],[0,0.003],[0,0]]]}},
                {"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[0.1,0.1]}},
                {"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[181,0]}}]}
            response = client.post("/process",data={
                "files":(io.BytesIO(json.dumps(payload).encode()), "synthetic.geojson"),
                "simplify":"true", "autofix":"false", "identify_candidates":"true"})
            self.assertEqual(response.status_code,200)
            sid=response.json["session_id"]
            for _ in range(200):
                state=client.get("/status/"+sid).json
                if state["finished"]:
                    break
                time.sleep(0.05)
            self.assertTrue(state["finished"],state)
            self.assertFalse(state["error"],state)
            report=client.get("/api/data/"+sid)
            self.assertEqual(report.status_code,200)
            rows=report.json["detailed_report_data"]
            self.assertEqual(len(rows),3)
            self.assertEqual(rows[0]["action_taken"],"Simplified")
            self.assertEqual(rows[1]["final_status"],"Valid")
            self.assertEqual(rows[2]["final_status"],"Requires Review")
            self.assertEqual(client.get("/results/"+sid).status_code,200)
            download=client.get("/download/"+sid)
            self.assertEqual(download.status_code,200)
            with zipfile.ZipFile(io.BytesIO(download.data)) as archive:
                result=json.loads(archive.read("04_processed_valid/synthetic_valid.geojson"))
                self.assertEqual(len(result["features"]),2)
                self.assertEqual(len(result["features"][0]["geometry"]["coordinates"][0]),5)
                self.assertIn("00_original_with_ids/synthetic.geojson",archive.namelist())
            download.close()

if __name__ == "__main__":
    unittest.main()
