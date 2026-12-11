# PQC Discover and Qualify


Scans the RHEL hosts from Deploy Cloud Stack in AWS for post-quantum cryptography (PQC) readiness using [`pqc.ansible`](https://github.com/ansible-tmm/pqc.ansible). The job writes a Cryptographic Bill of Materials (CBOM) for each host, checks each CBOM against the framework profiles that ship with the collection (NIST IR 8547, CNSA 2.0, BSI TR-02102-1, EU PQC, PCI DSS 12.3.3), and publishes an HTML and JSON fleet report to the cloud stack report server. The scan reads the hosts and does not change them.

> **Coming soon:** Windows support for PQC discovery. This job scans RHEL hosts only for now. Windows hosts will be added once `pqc.ansible` can build Windows CBOMs and reports.

## Prerequisites

- Run **Deploy Cloud Stack in AWS** to create the target VMs (`aws-rhel9`, `aws-rhel10`) and the report server (`reports`)
- SSH private key on **APD Machine Credential**
- The job's execution environment must include the `pqc.ansible` collection. The **Product Demos EE** built from [`execution_environments/`](https://github.com/ansible/product-demos/tree/main/execution_environments) includes it.

## Job templates

| Template | Playbook | Description |
|----------|----------|-------------|
| PQC Discover and Qualify | [`linux/pqc_discover_and_qualify.yml`](../pqc_discover_and_qualify.yml) | Imports `pqc.ansible.discover_and_qualify`, then copies the report to the report server |

This job template does not depend on the Deploy Cloud Stack workflow and is not part of it. Launch it on its own once the stack is up.

## Survey prompts

| Prompt | Variable | Type | Required | Default |
|--------|----------|------|----------|---------|
| Report server | `_report_server` | text | Yes | `reports` |

## Limit

The imported playbook scans every host in the job limit except `localhost`, so the template sets **Limit** to `localhost:aws-rhel9:aws-rhel10` and prompts for it at launch. If you change the limit:

- **Keep `localhost` in it.** The report is built and published by plays that run on `localhost`. If the limit leaves out `localhost`, those plays are skipped and the job still finishes, but with no report.
- Add only Linux hosts. Leave out Windows hosts and the report server.
- The report server does not need to be in the limit because the playbook reaches it with `delegate_to`.

## How it works

1. **Read cryptographic posture** (`pqc.ansible.crypto_posture_snapshot`): collects crypto policies, SSH, TLS, certificates, keystores, and OpenSSL runtime data from each host in the limit.
2. **Score each host**: normalizes the findings and writes a CBOM for each host on the execution node.
3. **Judge the CBOMs**: qualifies each CBOM against each framework profile and builds `profile-report.html` and `profile-report.json`.
4. **Publish**: installs and starts httpd on the report server if needed, then copies the report directory to `/var/www/html/pqc/`.

The job prints the report URL at the end and also saves it as the `pqc_report_url` artifact:

```
http://<reports public IP>/pqc/profile-report.html
```

The CBOMs and per-profile verdict JSON files are in the same directory: `http://<reports public IP>/pqc/`.

> **Note:** The job leaves the upstream `pqc_report_host` variable unset. If you set it, the upstream playbook also deploys nginx on port 8080 on that host. The Deploy Cloud Stack security group does not open port 8080.

## Optional extra vars

These upstream variables can be added to the job template's extra vars:

| Variable | Description | Default |
|----------|-------------|---------|
| `pqc_profiles` | Comma-separated list of profile ids to check against | All six shipped profiles |
| `pqc_as_of` | ISO date used for every profile verdict | Each CBOM's timestamp |
| `pqc_write_asset_report` | Also write a remediation report for each host under `remediation/` | `false` |

## Related demos

| Demo | Description |
|------|-------------|
| 🚀 [Deploy Cloud Stack in AWS](../../cloud/docs/deploy-cloud-stack.md) | Deploy the hosts to scan and the report server |
| 🩹 [Patch Cloud Stack in AWS](../../cloud/docs/patch-cloud-stack.md) | Also publishes a report to the same report server |
