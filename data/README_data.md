# Beijing Multi-Site Air Quality

Song Chen (2017), Beijing Multi-Site Air Quality, University of California, Irvine Machine Learning Repository. [Dataset and persistent identifier](https://doi.org/10.24432/C5RK5G) · [Record](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data) · [License, CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The license permits sharing and adaptation with attribution, a license link and a description of changes. No endorsement is implied. This archive contains the unmodified inner ZIP of station files. The repository's unrelated outer files are excluded.

## Provenance

| Input | Bytes | SHA-256 |
|---|---:|---|
| UCI download | 8,192,212 | b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4 |
| raw/PRSA2017_Data_20130301-20170228.zip | 7,959,991 | d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8 |

To recover a missing archive from the project root, run the following commands. The ingestion script also checks the two hashes when downloading. A checksum mismatch stops the pipeline.

```bash
curl --fail --location --output uci.zip 'https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip'
unzip -p uci.zip PRSA2017_Data_20130301-20170228.zip > data/raw/PRSA2017_Data_20130301-20170228.zip
sha256sum uci.zip data/raw/*.zip
```

## Schema and transformations

The twelve station files contain 420,768 rows. Each has 35,064 consecutive hours from March 1, 2013, 00:00 to February 28, 2017, 23:00. The recorded clock is preserved. The fields are No, year, month, day, hour, PM2.5, PM10, SO2, NO2, CO, O3, TEMP, PRES, DEWP, RAIN, wd, WSPM and station. The pollutant concentrations use µg/m³. Temperature and dew point use °C, pressure uses hPa, rainfall uses mm, wind direction is categorical and wind speed uses m/s. Only station, time and PM2.5 enter the study.

The processed hourly_pm25.csv.gz has an hour column followed by twelve alphabetically ordered station columns. It contains 412,029 observed PM₂.₅ readings. The 8,739 missing readings are blank. Processing pivots measured data and preserves missingness. Controlled masking and one-reading retrieval take place in memory. No missing concentration is generated or supplied as truth.

## Decision and forecast records

The processed/actions directory stores one NumPy archive per scenario. SHA256SUMS was generated before alternative outcomes were scored. Integer t is the zero-based origin in the hourly panel, seed identifies the mask stream, c contains alphabetically sorted station indices, and gaps contains the withheld durations. Each deterministic policy field records a zero-based position within c. Random selection uses the exact mean over all single actions. No future values or action rewards enter these records.

The processed/replay files record individual next-hour forecasts for the primary, transfer and additional partial cases, with station names and targets. Forecast axes are case, action and destination. The first action makes no request, intermediate actions follow c, and the last action retrieves all candidate current readings. Targets may contain missing values only in the partial file. All policies in the same case use identical observed targets. To read any of these files use numpy.load with allow_pickle=False.

There are 6,704 complete test origins and 1,996 additional eligible partial origins. These correspond to 8,700 distinct eligible origins in the expanded analysis. The primary and transfer analyses each use five masks per complete origin. Replays concern delayed, recoverable measurements. The dataset cannot establish the reason for naturally missing values or the success of real retransmission.
