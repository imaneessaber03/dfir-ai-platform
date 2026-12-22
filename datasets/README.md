# Synthetic Test Data

Do not commit personal data or real disk images to the repository. Create a small synthetic ext4 filesystem image from PowerShell after the Docker application service has started:

```powershell
docker compose exec app sh -c 'mkdir -p /tmp/demo; echo "synthetic test document" > /tmp/demo/note.txt; truncate -s 8M /tmp/demo.img; mkfs.ext4 -q -F -d /tmp/demo /tmp/demo.img'
docker compose cp app:/tmp/demo.img ./datasets/demo.img
```

This is a filesystem image without a partition table. A non-zero return code from `mmls` is expected if no partition table is recognized; `fsstat` and `fls` can inspect the filesystem when The Sleuth Kit is available. The procedure does not mount or access a physical disk.

Verify the hash of the generated image with:

```powershell
Get-FileHash ./datasets/demo.img -Algorithm SHA256
```

Import the image through the local interface and compare its hash with the investigation result.
