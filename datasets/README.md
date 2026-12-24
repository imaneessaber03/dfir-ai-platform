# Synthetic Demonstration

The two examples use generated evidence. Follow the [deployment guide](../docs/deployment.md) to reproduce them. The result below can be reviewed directly on GitHub.

## Sample Investigation Result

This excerpt represents the generated report for the synthetic SSH case. All six records refer to the documentation address `192.0.2.10`.

| Output | Recorded value |
|---|---|
| Observations | Six normalized SSH authentication events |
| Finding F01 | Repeated failed logons followed by success from the same IP within five minutes |
| Review priority and confidence | Medium |
| Evidence | `E001:1`–`E001:5` are five failures between 12:00:01 and 12:00:05 UTC. `E001:6` records a success at 12:00:06 UTC. |
| ATT&CK mapping | `T1110.001` for a password-guessing pattern, subject to analyst verification |
| Analyst follow-up | Compare the account, source address, NAT and MFA records, and check whether the user recognizes the successful session. |

## Disk Image Acquisition in the Dashboard

Create a small ext4 filesystem in the running application container and copy it to the local evidence folder.

```powershell
docker compose exec app sh -c 'mkdir -p /tmp/dfir-demo/var/log; echo "synthetic test document" > /tmp/dfir-demo/note.txt; echo "2026-01-08T12:00:06Z lab sshd[1234]: Accepted password for analyst from 192.0.2.10 port 51234 ssh2" > /tmp/dfir-demo/var/log/auth.log; truncate -s 8M /tmp/dfir-demo.img; mkfs.ext4 -q -F -d /tmp/dfir-demo /tmp/dfir-demo.img'
docker compose cp app:/tmp/dfir-demo.img ./datasets/demo.img
(Get-FileHash ./datasets/demo.img -Algorithm SHA256).Hash
```

Start the collector with the `datasets` directory or use **Browse this computer** to select `demo.img`. In **New investigation → Disk image**, enter the generated SHA-256 and run the acquisition. The image is a direct ext4 filesystem with no partition table. The collector can recover `auth.log` and report the recorded authentication. To demonstrate the filesystem listing, use **Quick RAW inspection** and inspect the Sleuth Kit output for `note.txt`.

## Incident Report With a Synthetic SSH Pattern

From the repository root with the collector environment installed, generate six synthetic authentication records and run the investigation.

```powershell
New-Item -ItemType Directory -Force data/demo-input | Out-Null
1..5 | ForEach-Object { "2026-01-08T12:00:0${_}Z lab sshd[1234]: Failed password for analyst from 192.0.2.10 port 51234 ssh2" } | Set-Content -Encoding ascii data/demo-input/auth.log
Add-Content -Encoding ascii data/demo-input/auth.log "2026-01-08T12:00:06Z lab sshd[1234]: Accepted password for analyst from 192.0.2.10 port 51234 ssh2"
.\.venv\Scripts\python.exe -m backend.agent.acquire data/demo-case --host synthetic-ssh-lab --operator demo --source auth data/demo-input/auth.log --investigate
.\.venv\Scripts\python.exe -m backend.agent.publish_local data/demo-case
```

The pipeline correlates the failed attempts and the later success from the same documentation address. Open the local report URL printed by the transfer command and inspect the referenced events, timeline and response recommendations. Download the PDF or use **AI review** to review the prioritization. Use a fresh case folder if you repeat the acquisition.

The generated disk image and case directory are excluded from Git.
