# Storage speed on the T410

## RAID volume benchmarks

The Plex volume read a new 2 GiB file at 350 MiB/s. The system volume read at 279 MiB/s and wrote it over 12 times faster than Plex. These are volume-level results on my PERC 6/i. Linux sees two virtual disks and the health collector sees six physical drives.

| fio workload, median of three | System and models (/dev/sda) | Plex (/dev/sdb) |
| --- | ---: | ---: |
| Sequential read, 1 MiB blocks | 278.6 MiB/s | 349.7 MiB/s |
| Sequential write, 1 MiB blocks | 272.8 MiB/s | 22.0 MiB/s |
| Random read, 4 KiB | 159.7 IOPS | 191.5 IOPS |
| Random write, 4 KiB, fdatasync per write | 397.1 IOPS | 22.0 IOPS |

The system directory is on LUKS/Btrfs. Plex is on the NTFS3 mount at `/srv/plex-media`, 92% full at the start. Each test used one worker at queue depth one. I alternated which volume went first between rounds. Each round used a fresh 2 GiB scratch file on each filesystem. Only the Btrfs scratch directory had copy-on-write disabled. fio requested direct I/O, refilled the write buffers, and flushed at the end of each write job. Each random job issued 1,024 operations across the file. Device counters include other I/O on the live server. Controller caching, free space, filesystem and allocation all affect these figures. [All 24 samples and device counters](fio.csv)

## Reproduce the storage test

I built [fio 3.38](https://github.com/axboe/fio/releases/tag/fio-3.38) with `./configure --disable-libnfs && make -j24 fio`. The source archive SHA-256 was `73b3ca18a66fb88a90dae73b9994fdd18d35161d914ffe2089380760af5533cf`. Run the script with directories on the two mounted volumes and a new output file. The script cleans up its temporary directories when it finishes.

```bash
python3 bench.py /path/to/fio /path/on/system-volume /srv/plex-media fio-results.csv
```
