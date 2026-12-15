UrbanPulse is a PySpark ETL pipeline that extracts Citi Bike GBFS data,
transforms it, writes Parquet outputs, and loads the results into Supabase
PostgreSQL.

Configure `SUPABASE_URL` and `SUPABASE_SECRET_KEY` in `.env`. The pipeline
uses the Supabase Data REST API, so a PostgreSQL connection string is not
required. Keep the secret key private. Create the tables using
`database/schema.sql` if they do not already exist, then run:

```powershell
python main.py
```

The processed Parquet datasets are written under `data/staged/`. To view them
in the dashboard, run:

```powershell
streamlit run dashboard.py
```