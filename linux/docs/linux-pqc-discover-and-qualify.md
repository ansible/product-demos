# PQC Discover and Qualify


Scans Linux hosts for post-quantum cryptography (PQC) readiness using [`pqc.ansible`](https://github.com/ansible-tmm/pqc.ansible). The job writes a Cryptographic Bill of Materials (CBOM) for each host, checks each CBOM against the framework profiles that ship with the collection (NIST IR 8547, CNSA 2.0, BSI TR-02102-1, EU PQC, PCI DSS 12.3.3), and publishes an HTML and JSON fleet report to the AWS S3 report bucket under `pqc_profile/`. By default it targets the hosts from Deploy Cloud Stack in AWS. The scan reads the hosts and does not change them.

> **Coming soon:** Windows support for PQC discovery. This job scans RHEL hosts only for now. Windows hosts will be added once `pqc.ansible` can build Windows CBOMs and reports.

## Prerequisites

- Run **Deploy Cloud Stack in AWS** to create the target VMs (`aws-rhel9`, `aws-rhel10`) and publish the VPC report, which creates the S3 report bucket (`reports-pd-<AWS account ID>`). To use your own hosts instead, see [Run without Cloud Stack](#run-without-cloud-stack).
- SSH private key on **APD Machine Credential**
- **AWS** credential. The job uses it to publish the report to S3.
- The job's execution environment must include the `pqc.ansible` collection. The **Product Demos EE** built from [`execution_environments/`](https://github.com/ansible/product-demos/tree/main/execution_environments) includes it.

## Job templates

| Template | Playbook | Description |
|----------|----------|-------------|
| PQC Discover and Qualify | [`linux/pqc_discover_and_qualify.yml`](../pqc_discover_and_qualify.yml) | Imports `pqc.ansible.discover_and_qualify`, then publishes the report to S3 via `demo.cloud.build_report_s3` |

This job template does not depend on the Deploy Cloud Stack workflow and is not part of it. Launch it on its own once the stack is up.

## Survey prompts

| Prompt | Variable | Type | Required | Default |
|--------|----------|------|----------|---------|
| AWS Region | `create_vm_aws_region` | multiple choice | Yes | `us-east-2` |

Choose the region you picked for Deploy Cloud Stack in AWS. The VPC report created the S3 report bucket in that region, and the report URL depends on it.

## Limit

The imported playbook scans every host in the job limit except `localhost`, so the template sets **Limit** to `localhost:aws-rhel9:aws-rhel10` and prompts for it at launch. If you change the limit:

- **Keep `localhost` in it.** The report is built and published by plays that run on `localhost`. If the limit leaves out `localhost`, those plays are skipped and the job still finishes, but with no report.
- Add only Linux hosts. Leave out Windows hosts.

The job checks the limit before the scan starts. It fails with a message that shows the limit and the matched hosts if `localhost` is missing or no host besides `localhost` matches.

## Run without Cloud Stack

The defaults target the Deploy Cloud Stack hosts. To scan your own Linux hosts, you need:

- Linux hosts to scan, in the job template's inventory
- A machine credential on the job template that can SSH to every host and become root. The job uses `become` on the scanned hosts.
- The **AWS** credential. If the S3 report bucket does not exist yet, the job creates it as a public static website, the same way the VPC report does.

At launch, set **Limit** to `localhost:` followed by your hosts or groups, for example `localhost:rhel_servers` or `localhost:web01:web02`.

## How it works

1. **Read cryptographic posture** (`pqc.ansible.crypto_posture_snapshot`): collects crypto policies, SSH, TLS, certificates, keystores, and OpenSSL runtime data from each host in the limit.
2. **Score each host**: normalizes the findings and writes a CBOM for each host on the execution node.
3. **Judge the CBOMs**: qualifies each CBOM against each framework profile and builds `profile-report.html` and `profile-report.json`.
4. **Publish** (`demo.cloud.build_report_s3`): syncs the report tree into the `pqc_profile/` folder of the S3 report bucket and uploads `profile-report.html` as `pqc_profile/index.html`, so the folder URL renders the report. The job only writes keys under `pqc_profile/`. The VPC report's `index.html` at the bucket root and other reports in the bucket are not changed. Files are compared by checksum, so if nothing changed, a rerun uploads nothing.

The job prints the report URL at the end and also saves it as the `pqc_report_url` artifact:

```
http://reports-pd-<AWS account ID>.s3-website.<region>.amazonaws.com/pqc_profile/index.html
```

The CBOMs and per-profile verdict JSON files are under the same prefix, for example `.../pqc_profile/profile-report.json`.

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
| 🚀 [Deploy Cloud Stack in AWS](../../cloud/docs/deploy-cloud-stack.md) | Deploy the hosts to scan and publish the VPC report that creates the S3 report bucket |
| 📊 [AWS VPC Report](../../cloud/docs/cloud-vpc-report.md) | Publishes the VPC report to the root of the same S3 bucket |
