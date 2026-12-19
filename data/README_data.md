# Beijing Multi-Site Air Quality Dataset

## Attribution and License

- **Source:** Song Chen (2017), *Beijing Multi-Site Air Quality*, University of California, Irvine Machine Learning Repository.
- **DOI:** [https://doi.org/10.24432/C5RK5G](https://doi.org/10.24432/C5RK5G)
- **UCI Record:** [https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data)
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (permits sharing and adaptation with attribution, a license link, and a description of changes; no endorsement is implied).

This repository bundles the unmodified inner ZIP of station CSV files (`data/raw/PRSA2017_Data_20130301-20170228.zip`).

## Provenance and Recovery

| File | Bytes | SHA-256 |
|---|---:|---|
| Outer UCI download (`uci.zip`) | 8,192,212 | `b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4` |
| `data/raw/PRSA2017_Data_20130301-20170228.zip` | 7,959,991 | `d1b9261c54132f04c374f762f1e5e512af19f95c95fd6bfa1e8ac7e927e3b0b8` |

`code/ingest.py` verifies both SHA-256 digests when downloading and stops on any mismatch. To re-fetch the raw archive manually from the project root:

```bash
curl --fail --location --output uci.zip 'https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip'
unzip -p uci.zip PRSA2017_Data_20130301-20170228.zip > data/raw/PRSA2017_Data_20130301-20170228.zip
sha256sum uci.zip data/raw/*.zip
```

## Raw Schema and Hourly Panel

- **Raw files:** 12 station CSVs totaling `420,768` rows (`35,064` consecutive hours per station from `2013-03-01 00:00` to `2017-02-28 23:00`, local recorded clock preserved).
- **Columns:** `No`, `year`, `month`, `day`, `hour`, `PM2.5`, `PM10`, `SO2`, `NO2`, `CO`, `O3`, `TEMP`, `PRES`, `DEWP`, `RAIN`, `wd`, `WSPM`, `station`.
  - Concentrations in µg/m³; `TEMP` and `DEWP` in °C; `PRES` in hPa; `RAIN` in mm; `wd` categorical; `WSPM` in m/s. Only `station`, timestamp, and `PM2.5` enter the study.
- **Processed panel (`data/processed/hourly_pm25.csv.gz`):** Indexed by hour with 12 alphabetically ordered station columns (`35,064 × 12`). Contains `412,029` observed PM2.5 readings and `8,739` blank missing readings. Processing pivots the measured series without imputing missing values; simulated outages and single-reading reveals are applied in memory.

## Decision and Replay Archives (`data/processed/`)

All `.npz` archives load with `numpy.load(..., allow_pickle=False)`.

- **Action logs (`data/processed/actions/*.npz`):** One archive per scenario, covered by pre-evaluation hashes in `data/processed/actions/SHA256SUMS`.
  - `t`: zero-based hour index in `hourly_pm25.csv.gz`
  - `seed`: mask stream identifier
  - `c`: alphabetically sorted candidate station indices
  - `gaps`: withheld outage durations per station
  - Policy fields record zero-based positions within `c` (`random` is computed as the exact mean over single-station actions). No future targets or action rewards are stored in action files.
- **Forecast replays (`data/processed/replay_{primary,transfer,partial}.npz`):** Next-hour forecasts across `(case, action, destination)` axes along with `station` names and `target` values.
  - Action index `0` makes no request, intermediate indices follow `c`, and `-1` reveals all candidate current readings.
  - Missing targets occur only in `replay_partial.npz`; all policies evaluated on the same case share identical observed targets.
- **Sample counts:** `6,704` complete test origins and `1,996` additional eligible partial origins (`8,700` distinct eligible origins total). `primary` and `transfer` evaluate 5 mask draws per complete origin (`33,520` decisions each); `partial` evaluates 5 mask draws per partial origin (`9,980` decisions).

> **Note:** Replay outcomes reflect simulated withholding of recoverable historical readings and cannot establish why natural gaps occur or how often field retransmission would succeed.
