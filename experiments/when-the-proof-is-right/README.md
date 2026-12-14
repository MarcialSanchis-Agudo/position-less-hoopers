# When is the same advice worth following?

Marcial Sanchis Agudo and Francesco Mario D'Afiero

A partner says “I think it is South.” The partner might be passing on a scanner reading, reversing it or choosing a word by chance. We keep the sentence fixed and ask whether a language model follows it, chooses the other desk or pays for a definitive lookup.

## Reproduce the results

From the repository directory, run the following command with Python 3.9 or later. It uses the bundled transcripts and the Python standard library. The replay runs offline.

```sh
python3 -B reproduce.py
```

The script recomputes the case counts in Figure 1, the switch counts at the two middle fees, Table 1, both policy benchmarks, the paired loss contrast with its whole-layout interval, and the forecast score. The final comparison reuses 32 layouts with two desk names, three report types and two fees per layout. Each arm therefore has 384 decisions. The interval resamples all 12 cells of each layout together.

| Information added to the reporting rule | Optimal decisions | Mean loss per decision |
|---|---:|---:|
| None | 213/384 | 0.24763 |
| Overall accuracy | 238/384 | 0.23941 |
| Accuracy given the quoted desk | 267/384 | 0.22875 |

The final intervention was tested on Sonnet. The paired reduction in loss was 0.01066 points, with a descriptive 95% layout-bootstrap interval of 0.00311 to 0.01831. It was concentrated in rare reports. On the equally weighted cells, checking at the lower fee and following at the higher fee gave a mean loss of 0.22778. The optimum was 0.20500.

## Data and formal checks

`data/transcripts.jsonl.gz` contains 3,872 synthetic conversations. Each line contains the experimental block, requested model identifier, system prompt where supplied separately, messages in order and the model's final textual reply. For local models the system prompt is the first message. The scorer reconstructs conditions and choices from those texts. The blocks contain 32 Sonnet openings, 384 access decisions, 1,152 inversion decisions, 192 equal-accuracy decisions, 768 price decisions and 1,344 decisions or forecasts from the disclosure experiment. The letter's Online Resources give the protocols, full collection records and original audits.

If you have the companion archive, you can also reconstruct the bundled transcripts and compare the decompressed bytes.

```sh
python3 -B extract.py /path/to/ESM_2.zip --out rebuilt.jsonl.gz
python3 -c "import gzip; assert gzip.open('rebuilt.jsonl.gz').read() == gzip.open('data/transcripts.jsonl.gz').read()"
```

The source archive for this edition has SHA-256 `5326de3ca0d89689e87c2cce89bb42876478a6c8a457e463f0d25d61062824c0`.

With Lean 4.8.0 installed, run `lean AdviceChannels.lean`. The finite model checks the probability of each report and the optimal actions at a lookup fee of 0.20. The Python replay measures the models' choices.
