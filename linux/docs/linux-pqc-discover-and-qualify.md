# PQC Discover and Qualify


Scans Linux hosts for post-quantum cryptography (PQC) readiness using [`pqc.ansible`](https://github.com/ansible-tmm/pqc.ansible). The job writes a Cryptographic Bill of Materials (CBOM) for each host, checks each CBOM against the framework profiles that ship with the collection (NIST IR 8547, CNSA 2.0, BSI TR-02102-1, EU PQC, PCI DSS 12.3.3), and publishes an HTML and JSON fleet report to a report server. By default it targets the hosts from Deploy Cloud Stack in AWS. The scan reads the hosts and does not change them.

> **Coming soon:** Windows support for PQC discovery. This job scans RHEL hosts only for now. Windows hosts will be added once `pqc.ansible` can build Windows CBOMs and reports.

## Prerequisites

- Run **Deploy Cloud Stack in AWS** to create the target VMs (`aws-rhel9`, `aws-rhel10`) and the report server (`reports`). To use your own hosts instead, see [Run without Deploy Cloud Stack](#run-without-deploy-cloud-stack).
- SSH private key on **APD Machine Credential**
- The job's execution environment must include the `pqc.ansible` collection. The **Product Demos EE** built from [`execution_environments/`](https://github.com/ansible/product-demos/tree/main/execution_environments) includes it.

## Job templates

| Template | Playbook | Description |
|----------|----------|-------------|
| PQC Discover and Qualify | [`linux/pqc_discover_and_qualify.yml`](../pqc_discover_and_qualify.yml) | Imports `pqc.ansible.discover_and_qualify`, then publishes the report via `demo.patching.report_server` |

This job template does not depend on the Deploy Cloud Stack workflow and is not part of it. Launch it on its own once the stack is up.

## Survey prompts

| Prompt | Variable | Type | Required | Default |
|--------|----------|------|----------|---------|
| Report server | `_report_server` | text | Yes | `reports` |

The report server must be a host in the job inventory. The playbook reaches it with `delegate_to`, so it does not need to be in the limit.

## Limit

The imported playbook scans every host in the job limit except `localhost`, so the template sets **Limit** to `localhost:aws-rhel9:aws-rhel10` and prompts for it at launch. If you change the limit:

- **Keep `localhost` in it.** The report is built and published by plays that run on `localhost`. If the limit leaves out `localhost`, those plays are skipped and the job still finishes, but with no report.
- Add only Linux hosts. Leave out Windows hosts and the report server.
- The report server does not need to be in the limit because the playbook reaches it with `delegate_to`.

The job checks the limit before the scan starts. It fails with a message that shows the limit and the matched hosts if `localhost` is missing or no host besides `localhost` matches.

## Run without Cloud Stack

The defaults target the Deploy Cloud Stack hosts. To scan your own Linux hosts, you need:

- Linux hosts to scan, in the job template's inventory
- A host for the report server, in the same inventory. The job uses `demo.patching.report_server` to ensure httpd and `/var/www/html/reports/`, then copies the report there. Port 80 must be reachable from your browser.
- A machine credential on the job template that can SSH to every host and become root. The job uses `become` on the scanned hosts and the report server.

At launch, override two prompts:

| Prompt | Default | Override |
|--------|---------|----------|
| **Limit** | `localhost:aws-rhel9:aws-rhel10` | `localhost:` followed by your hosts or groups, for example `localhost:rhel_servers` or `localhost:web01:web02` |
| **Report server** survey | `reports` | Inventory hostname of your report server, for example `report01` |

Keep `localhost` in the limit and leave the report server out of it. The report URL uses the report server's `ansible_host`, or its inventory hostname if `ansible_host` is not set.

## How it works

1. **Read cryptographic posture** (`pqc.ansible.crypto_posture_snapshot`): collects crypto policies, SSH, TLS, certificates, keystores, and OpenSSL runtime data from each host in the limit.
2. **Score each host**: normalizes the findings and writes a CBOM for each host on the execution node.
3. **Judge the CBOMs**: qualifies each CBOM against each framework profile and builds `profile-report.html` and `profile-report.json`.
4. **Publish**: ensures httpd and `/var/www/html/reports/` via `demo.patching.report_server`, copies the report tree into that directory, and refreshes the landing page so the profile report appears alongside other reports.

The job prints the report URL at the end and also saves it as the `pqc_report_url` artifact:

```
http://<reports public IP>/reports/profile-report.html
```

The CBOMs and per-profile verdict JSON files are in the same directory: `http://<reports public IP>/reports/`. The report server index at `http://<reports public IP>/` links to every `*.html` under `/reports/`.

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
