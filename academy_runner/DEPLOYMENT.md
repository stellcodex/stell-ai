# Academy development deployment (not production)

From the repository root, on a dedicated development host:
```powershell
python -m unittest discover -s tests -p "test_academy*.py" -v
docker compose -f compose.academy.yml config
docker compose -f compose.academy.yml build academy
docker compose -f compose.academy.yml up -d academy
docker compose -f compose.academy.yml logs --tail 50 academy
docker compose -f compose.academy.yml stop academy
```

The model is disabled by default. Set ACADEMY_MODEL to an installed local
Ollama model only after confirming available RAM and host connectivity.
Do not expose Ollama publicly. The 512 MiB limit applies only to the
coordinator, not the model server. No Docker socket or production credentials
are mounted. The named volume persists across normal container restarts;
do not use down -v. Backup and restore are separate work.
This service generates candidates, not verified learning or model training.
The isolated runner is not automatically invoked.
