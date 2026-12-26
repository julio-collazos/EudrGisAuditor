# 📂 EUDR GIS Auditor

<image src="./EudrGisAuditor.png"><image>

The **EUDR GIS Auditor** is a local, open-source geospatial quality-assurance tool for preparing production-location datasets. It helps inspect Shapefile and GeoJSON inputs, flag geometry issues, and review outputs on a map. Its results are technical screening results, not a determination of legal compliance or a guarantee of acceptance by the EU Information System.

## Regulatory and technical context (December 2026)

- The main EUDR obligations apply from 30 December 2026; qualifying micro and small undertakings generally have until 30 June 2027, subject to product and transitional exceptions. See the [Commission's December 2026 update](https://trade.ec.europa.eu/access-to-markets/en/news/eudr-regulation-takes-effect-30-december-2026).
- Obligations now depend on the actor's role. Upstream operators exercise due diligence and submit statements; eligible micro/small primary operators have a simplified declaration regime and may provide a postal address instead of coordinates. Downstream operators and traders have different obligations. See [roles and responsibilities](https://green-forum.ec.europa.eu/nature-and-biodiversity/deforestation-regulation-implementation/eudr-roles-and-responsibilities_en).
- Where geolocation is required, Article 2(28) of the [consolidated regulation](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02023R1115-20260918) specifies at least six decimal digits and requires polygon boundaries for non-cattle production plots larger than four hectares. A point may suffice at or below four hectares; polygon conversion is not mandatory.
- The [Commission's GeoJSON specification (17 August 2026)](https://eudr.webcloud.ec.europa.eu/tracesnt/help/eudr-documentation/operator/geojson-description.html) uses WGS84 longitude/latitude coordinates. The system truncates to six decimal places, which can damage topology. The auditor conservatively flags excess precision instead of silently rounding. Polygon holes and self-intersections require attention. Type II files must include the producer country; the total GeoJSON upload is subject to the 25 MB per-DDS limit.

## What this tool checks

- WGS84 input CRS, coordinate bounds and excess precision; single-point and single-polygon geometry validity; interior rings; multipart polygon decomposition.
- Geometry repair and simplification are **opt-in**. A repaired/simplified result is checked again before export. Repairs producing different geometry types or multiple parts are sent for manual review; the traceable original is retained for comparison. Review all boundary changes against the source.
- Unchanged single polygons with an estimated area below 4 ha may be flagged for optional point conversion. Exploded parts and altered polygons are excluded. The conversion uses an interior point and estimates the polygon area rather than substituting a default. Confirm the whole plot's actual size and commodity before using the output.
- Area is an approximation based on the centroid's UTM zone; cross-zone, antimeridian and polar cases require independent assessment. Numeric and country-code attributes are screened separately, not certified.
- This is not a full TRACES validator: it does not determine legal roles, product scope, deforestation, land tenure, source accuracy, or whether the supplied properties meet all Type I/II or DDS requirements. Check file size, schema, and actual submission requirements separately. No production TRACES submission has been tested.


---

## 🛠️ Setup & Installation

Run locally using a Conda environment. Docker configuration is available but remains experimental.

1. **Clone the repository:**

   ```bash
   git clone https://github.com/julio-collazos/EudrGisAuditor.git
   cd EudrGisAuditor
   ```

2. **Start the application (using a Python environment):**
   
   **Step 1:** Create and Activate the Conda Environment:
   
   Create a new environment with Python 3.10:

   ```bash
   conda create -n eudrgisauditor python=3.10 -y
   conda activate eudrgisauditor
   ```
   **Step 2:** Install Dependencies

   Install GDAL via Conda, then install the remaining packages from requirements.txt:
   ```bash
   conda install -c conda-forge gdal=3.6.2 -y
   pip install -r requirements.txt
   ```
   **Step 3:** Launch the Application


   Run the main script:
   ```bash
   python start.py
   ```

   Once launched, you're ready to explore the tool!

3. **Access the app:**
   Open your browser and navigate to 👉 [http://localhost:5000](http://localhost:5000)

---

## 🚀 Features

* **Geospatial Auditing** → Checks for geometry issues (e.g., self-intersections) and validates against standards like **WGS84**.
* **Automatic Fixes** → Attempts opt-in repair and revalidates the resulting geometry; review boundary changes.
* **Data Partitioning** → Classifies features as **passed geometry checks**, **needs review**, or **conversion candidates** (e.g., small polygons → points).
* **Interactive Visualization** → Audit findings are displayed in a **dashboard** and on a **Leaflet-based map**, making flagged entities easy to inspect.

---

## ➡️ Roadmap / Next Steps

* 🔑 **User Authentication** → Add login system for managing sessions and data access.
* 📂 **Support Additional Formats** → Expand compatibility with more GIS formats.
* 🗄️ **Database Integration** → Store and manage audit results for long-term tracking.
* 🐳 **Production-Ready Docker** → Stabilize the container for reliable deployment in production environments (currently experimental).
---

## Regression tests

Run with GDAL Python bindings and Flask installed:

```bash
python -m unittest discover -s tests -v
```

Synthetic tests cover simplification and repair output, review for unsafe splits, holes and precision, preservation of point and unsupported inputs, Shapefile IDs, and point conversion. The HTTP regression test also covers upload, report and ZIP download. No supplier data is required. The app has no authentication; use it locally, not as a publicly exposed service.
