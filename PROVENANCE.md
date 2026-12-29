# Measurements and source materials

The ERC P4 pilot supplies the retained stream and historical decoder. Its cumulative follow-up contains the original grouped stream, the frame ledger and the delta/shift comparison. The Firefox diagnostic comes from the ERC R002A strong-control audit in that same cumulative package. During this verification the recovered RGB frames were re-encoded to the historical P4 file byte for byte. The grouped Zstandard comparator wrote a different complete file and decoded its own representation in a separate process.

The fixed 256-row table records the selected DroidTask application, source ZIP member, order, dimensions, RGB digest and original PNG file length. The PNG total is the sum of historical file lengths. The new comparison used the archived P4 stream as its image source. Pixel reconstruction covers width, height and RGB samples in order. An original PNG may also contain metadata. The package includes measurements and source-file references. The screenshots themselves are available from the dataset distributors and may contain third-party application content. Obtain the inputs and dependencies under their own terms.

The GIF comparison comes from experiment R023C. The MobileLLM/AutoDroid project and the DroidTask dataset authors provide the original screen collection. NumPy, Pillow, python-zstandard, Zstandard and zlib are external dependencies. [AutoDroid dataset distribution](https://github.com/MobileLLM/AutoDroid/blob/newbranch/README.md) · [DroidTask overview](https://github.com/MobileLLM/DroidTask_DataOverview) · [Zstandard](https://github.com/meta/zstd)

| Experiment record (original archive hash) | SHA-256 |
| --- | --- |
| ERC R002, retained P4 stream and audit | `38d0deb1cad41c9d871efb3181d61404e3422190ac3ffaa5fbd1e13e88a99d67` |
| R023D/R002, comparison audit | `f4756158ec11259569a877bfb98b10fc6d52fe6b55ef16246c03fcd16cd940dd` |
| R023B, retained comparison | `70e31ff6d8e4c5657f03e3b4f9a734e474c9ffa970bcf5fb9b9c1d1fd2b70245` |
| R023C, GIF diagnostic | `658c52d4da3db11572b910a6f9d2787a22c24dc71da500064bb31007131e7c0d` |

The external snapshot diagnostic used every PNG shot from KeypadViewTest and ResourcesTest in the Paparazzi sample project at commit `30aa6403fede1a3e1af8c35444f9e734599764ad`. The source manifest records repository paths, Git object IDs and SHA-256 hashes. The archive digests are supplied separately. The new comparator was run on these exact PNGs. The note does not redistribute them. [Pinned snapshot directory](https://github.com/cashapp/paparazzi/tree/30aa6403fede1a3e1af8c35444f9e734599764ad/sample/src/test/snapshots/images)

The P4 research is credited to Piotr Wyszyński. The English note and verification scripts accompany the original codec and frame ledger. The grouped Zstandard comparison uses the same RGB frame history within each application. Obtain the source images from the listed providers.

The README figure is generated from the versioned CSV files. To regenerate it with Matplotlib installed, run `python3 figures/plot.py` from the repository root. [Figure source](figures/plot.py)
