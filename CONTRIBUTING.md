# Reporting a replication

A useful replication includes the version or commit, Python and compressor versions, the public input or a reproducible generator, and complete output sizes. Verify the decoder against the original input. Give the number and order of frames, grouping rule, image dimensions, alpha policy, and hashes of the RGB rasters. Use the same history boundary for P4 and Zstandard. Report the sum of independent PNGs separately. Count metadata that is required to reconstruct the measured representation.

For a proposed code change, run the commands in the root README and describe any change to the format or benchmark. Include a minimal fixture you have permission to redistribute.
