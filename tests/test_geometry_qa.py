import csv
import json
import tempfile
import unittest
from pathlib import Path
from osgeo import ogr, osr
from app.gis_processing.core import EudrGisQaAssistant
from app.gis_processing.transformations import validate_and_fix_geometry, batch_convert_candidates_to_points
from app.gis_processing.validation import ID_FIELD_NAME


def geom(wkt):
    return ogr.CreateGeometryFromWkt(wkt)


SQUARE = "POLYGON ((0 0,0.003 0,0.003 0.003,0 0.003,0 0))"
SMALL = "POLYGON ((0 0,0.0005 0,0.0005 0.0005,0 0.0005,0 0))"
REDUNDANT = "POLYGON ((0 0,0.0015 0,0.003 0,0.003 0.003,0 0.003,0 0))"
BOWTIE = "POLYGON ((0 0,0.001 0.001,0 0.001,0.001 0,0 0))"
HOLE = "POLYGON ((0 0,0.01 0,0.01 0.01,0 0.01,0 0),(0.001 0.001,0.002 0.001,0.002 0.002,0.001 0.002,0.001 0.001))"
REPAIR = "POLYGON ((0 0,0.001 0,0.001 0.001,0 0.001,0 0,0.001 0,0.001 0.001,0 0.001,0 0))"


class GeometryQA(unittest.TestCase):
    def test_simplification_output_not_original(self):
        original = geom(REDUNDANT)
        valid, _, action, result = validate_and_fix_geometry(original, False, True)
        self.assertTrue(valid)
        self.assertEqual(action, "Simplified")
        self.assertLess(result.GetGeometryRef(0).GetPointCount(), original.GetGeometryRef(0).GetPointCount())
        self.assertEqual(original.GetGeometryRef(0).GetPointCount(), 6)

    def test_successful_repair(self):
        original = geom(REPAIR)
        self.assertFalse(original.IsValid())
        valid, _, action, result = validate_and_fix_geometry(original, True, False)
        self.assertTrue(valid)
        self.assertEqual(action, "Auto-fixed")
        self.assertTrue(result.IsValid())
        self.assertFalse(original.IsValid())

    def test_split_repair_routed_to_review(self):
        for autofix in (False, True):
            valid, _, _, result = validate_and_fix_geometry(geom(BOWTIE), autofix, False)
            self.assertFalse(valid)
            self.assertIsNone(result)

    def test_reject_holes_range_precision_and_type(self):
        for wkt in (HOLE, "POINT (181 0)", "POINT (0.1234567 0)", "LINESTRING (0 0,1 1)",
                    "POLYGON ((0 0,0.0000004 0,0.0000004 0.001,0 0.001,0 0))",
                    "POLYGON ((180 0,181 0,181 1,180 1,180 0))"):
            with self.subTest(wkt=wkt):
                self.assertFalse(validate_and_fix_geometry(geom(wkt), True, True)[0])

    def test_full_workflow_and_conversion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            inputs=root/"inputs"
            inputs.mkdir()
            out=root/"session"/"result"
            features=[{"type":"Feature","properties":{"name":str(i)},
                       "geometry":json.loads(geom(wkt).ExportToJson())}
                      for i,wkt in enumerate([REDUNDANT, BOWTIE, SMALL, "POINT (0.1 0.1)", HOLE,
                                              "LINESTRING (0 0,1 1)", "POINT (0.1234567 0)", REPAIR])]
            (inputs/"synthetic.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features}))
            EudrGisQaAssistant(str(inputs),str(out),True,True,True).run()
            def read_layer(folder, suffix):
                return json.loads((out/folder/f"synthetic_{suffix}.geojson").read_text())["features"]
            valid=read_layer("04_processed_valid","valid")
            review=read_layer("05_processed_review_features","review")
            candidates=read_layer("06_candidates_for_conversion","candidates")
            self.assertEqual(len(valid),3)
            self.assertEqual(len(review),4)
            self.assertEqual(len(candidates),1)
            self.assertEqual(len(valid[0]["geometry"]["coordinates"][0]),5)
            self.assertEqual(valid[1]["geometry"]["type"],"Point")
            self.assertTrue(ogr.CreateGeometryFromJson(json.dumps(valid[2]["geometry"])).IsValid())
            self.assertEqual(len(json.loads((out/"00_original_with_ids"/"synthetic.geojson").read_text())["features"]),8)
            qa_id=candidates[0]["properties"][ID_FIELD_NAME]
            count,failed=batch_convert_candidates_to_points(root/"session",[qa_id])
            self.assertEqual((count,failed),(1,[]))
            converted=read_layer("04_processed_valid","valid")[-1]
            self.assertEqual(converted["geometry"]["type"],"Point")
            self.assertGreater(converted["properties"]["Area"],0)
            self.assertLess(converted["properties"]["Area"],4)
            self.assertEqual(read_layer("06_candidates_for_conversion","candidates"),[])

    def test_shapefile_traceability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            inputs=root/"inputs"
            inputs.mkdir()
            srs=osr.SpatialReference()
            srs.ImportFromEPSG(4326)
            ds=ogr.GetDriverByName("ESRI Shapefile").CreateDataSource(str(inputs/"plot.shp"))
            layer=ds.CreateLayer("plot",srs,ogr.wkbPolygon)
            feature=ogr.Feature(layer.GetLayerDefn())
            feature.SetGeometry(geom(SQUARE))
            layer.CreateFeature(feature)
            ds=None
            out=root/"out"
            EudrGisQaAssistant(str(inputs),str(out)).run()
            features=json.loads((out/"04_processed_valid"/"plot_shp_valid.geojson").read_text())["features"]
            self.assertEqual(features[0]["properties"][ID_FIELD_NAME],"plot_shp_0")

if __name__ == "__main__":
    unittest.main()
