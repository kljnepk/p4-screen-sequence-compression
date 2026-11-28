# P4 Tile Dictionary Codec for RGB Screen Sequences

Piotr Wyszyński · Research software and technical note

[![Verify research results on main](https://github.com/kljnepk/p4-screen-sequence-compression/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/kljnepk/p4-screen-sequence-compression/actions/workflows/verify.yml)

**P4 used 45.76% less space than the 256 source PNG files stored separately.** Across 13 Android applications it reduced **52,870,926 B to 28,677,463 B**, saving **24,193,463 B**. Decoding recovered all **256/256** frames in order with the original dimensions and RGB pixels. [Full technical note](STUDY.md)

![P4 saves 45.76 percent versus separate PNGs. Grouped Zstandard reaches 25.13 MB on the same 256 frames.](figures/screen-archives.png)

| Same 256 images | Total size | What each method can reuse |
| --- | ---: | --- |
| Original separate PNG files | 52,870,926 B | Each PNG is independent |
| P4 | 28,677,463 B | An exact dictionary of 16 × 16 RGB tiles within each application |
| Grouped Zstandard | 25,126,784 B | Earlier RGB frames within the same application |

Giving Zstandard the same image history produced a file **3,550,679 B smaller than P4**. It won in all 13 application groups. The codec preserves RGB samples, dimensions and order. Encoding an original PNG byte stream, PNG metadata or meaningful transparency is outside that contract. [Per-application measurements](data/per_application.csv) · [256-frame ledger](data/frames.tsv) · [Stream checksums](data/stream_hashes.json)

**Independent screenshot fixtures.** On four states of the same Paparazzi keypad, P4 used 11.43% fewer bytes than grouped Zstandard. On eight resource and language variants it used 2.41% more. The two suites together differed by 30 bytes. These twelve reference images were fully opaque. [Fixture results](data/paparazzi_results.csv)

## Try it

From the repository root, use Python 3.12. The ledger check needs only the standard library. The example builds three small images, writes a P4 file and verifies the decoded RGB bytes. The test suite also writes and reads the grouped Zstandard representation.

```sh
python3 verify.py
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python reproduction/example.py
.venv/bin/python -m unittest discover -s tests -v
```

For the original 256 frames, obtain the DroidTask archive and follow the full reproduction instructions. The manifest identifies the selected files and their order. The Paparazzi extension has its own pinned source revision. [Full reproduction](STUDY.md#reproduce-the-comparison) · [Paparazzi input manifest](data/paparazzi_inputs.csv)

## License and citation

Code in this repository is available under the [MIT license](LICENSE). Original prose, figures and the presentation of the measurement tables are available under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Third-party datasets and libraries retain their own terms. [Citation](CITATION.cff) · [Measurement provenance and credits](PROVENANCE.md) · [Reporting a replication](CONTRIBUTING.md)
