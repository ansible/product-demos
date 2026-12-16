# PQC Discover and Qualify


Scans Linux hosts for post-quantum cryptography (PQC) readiness using [`pqc.ansible`](https://github.com/ansible-tmm/pqc.ansible). The job writes a Cryptographic Bill of Materials (CBOM) for each host and checks each CBOM against the framework profiles that ship with the collection: NIST IR 8547 (standard and high impact), CNSA 2.0, BSI TR-02102-1, EU PQC (high risk), and PCI DSS 12.3.3. By default it publishes an HTML and JSON fleet report to the AWS S3 report bucket under `pqc_profile/`. You can [turn publishing off](#turn-off-s3-publishing). The scan reads the hosts and does not change them.

> **Coming soon:** Windows support for PQC discovery. This job scans Linux hosts only for now. Windows hosts will be added once `pqc.ansible` can build Windows CBOMs and reports.

## Setup

Pick one of the two paths below. Both use the **LINUX ǀ PQC Discover and Qualify** job template.

### Option A: Deploy Cloud Stack in AWS (default)

The template's defaults target the RHEL hosts that this path creates.

1. Load the templates:
   - **RHDP (demo.redhat.com):** run **APD ǀ Multi-demo setup**. The AWS and APD Machine credentials are already set up for you.
   - **Your own AAP:** run **APD ǀ Single demo setup** once with `cloud` and once with `linux`. Add your Access Key and Secret Key to the **AWS** credential and an SSH private key to **APD Machine Credential**.
2. Run [**Deploy Cloud Stack in AWS**](../../cloud/docs/deploy-cloud-stack.md). It creates `aws-rhel9` and `aws-rhel10`, syncs them into **Ansible Product Demos Inventory**, and publishes the VPC report, which creates the S3 report bucket (`reports-pd-<AWS account ID>`). Note the region you choose.
3. Launch **LINUX ǀ PQC Discover and Qualify**. Keep the default limit and pick the same **AWS Region** you used for the cloud stack.
4. Open the report URL printed at the end of the job.

### Option B: Bring your own Linux hosts

Use this path to scan hosts outside the cloud stack, such as lab VMs or on-premises servers.

1. Run **APD ǀ Single demo setup** with `linux` to load the job template.
2. Add your hosts to **Ansible Product Demos Inventory**, or to another inventory that you assign to the job template. The scan has been tested on RHEL 9 and RHEL 10.
3. Give the job template a machine credential that can SSH to every host and become root. You can add your key to **APD Machine Credential** or attach your own. The scan plays use `become`.
4. Choose where the report goes:
   - **S3 (default):** add an Access Key and Secret Key to the **AWS** credential. If the report bucket does not exist yet, the job creates it as a public static website, the same way the VPC report does. Pick any region in the **AWS Region** prompt.
   - **No AWS:** answer `false` to the **Publish the report to the AWS S3 report bucket?** prompt. See [Turn off S3 publishing](#turn-off-s3-publishing).
5. At launch, set **Limit** to `localhost:` followed by your hosts or groups, for example `localhost:rhel_servers` or `localhost:web01:web02`. See [Limit](#limit).

### Execution environment

The job runs in the organization's default **Product Demos EE**. That image must include the `pqc.ansible` collection and its Python dependencies. Images built from [`execution_environments/`](https://github.com/ansible/product-demos/tree/main/execution_environments) include them. If the job fails with `the playbook: pqc.ansible.discover_and_qualify could not be found`, update the **Product Demos EE** image.

## Job templates

| Template | Playbook | Description |
|----------|----------|-------------|
| LINUX ǀ PQC Discover and Qualify | [`linux/pqc_discover_and_qualify.yml`](../pqc_discover_and_qualify.yml) | Imports `pqc.ansible.discover_and_qualify`, then publishes the report to S3 via `demo.cloud.build_report_s3` unless `pqc_publish_s3` is `false` |

This job template does not depend on the Deploy Cloud Stack workflow and is not part of it. Launch it on its own.

## Survey prompts

| Prompt | Variable | Type | Required | Default |
|--------|----------|------|----------|---------|
| AWS Region | `create_vm_aws_region` | multiple choice | Yes | `us-east-2` |
| Publish the report to the AWS S3 report bucket? | `pqc_publish_s3` | multiple choice (`true` / `false`) | Yes | `true` |

- **AWS Region:** the region of the S3 report bucket. With the cloud stack, pick the region you chose for Deploy Cloud Stack in AWS, because the VPC report created the bucket there and the report URL depends on it. The job ignores this prompt when publishing is off.
- **Publish:** `true` uploads the report to S3. `false` skips the upload and does not use the AWS credential.

## Limit

The imported playbook scans every host in the job limit except `localhost`, so the template sets **Limit** to `localhost:aws-rhel9:aws-rhel10` and prompts for it at launch. If you change the limit:

- **Keep `localhost` in it.** The report is built and published by plays that run on `localhost`. If the limit leaves out `localhost`, those plays are skipped and no report is produced.
- Add only Linux hosts. Leave out Windows hosts.

The job checks the limit before the scan starts. It fails with a message that shows the limit and the matched hosts if `localhost` is missing or no host besides `localhost` matches.

## Reporting

### Default: AWS S3 report bucket

By default the last play uses `demo.cloud.build_report_s3` to publish to the same S3 bucket as the [AWS VPC Report](../../cloud/docs/cloud-vpc-report.md):

- It syncs the report tree (CBOMs, per-profile verdict JSON, `profile-report.html`, `profile-report.json`) into the `pqc_profile/` folder of the bucket.
- It uploads `profile-report.html` as `pqc_profile/index.html`, so the folder URL shows the report.
- It writes only keys under `pqc_profile/`. The VPC report's `index.html` at the bucket root and any other reports in the bucket are not changed.
- It compares files by checksum, so a rerun with unchanged results uploads nothing.

The job prints the report URL at the end and also saves it as the `reports_aws_report_url` artifact:

```
http://reports-pd-<AWS account ID>.s3-website.<region>.amazonaws.com/pqc_profile/index.html
```

The other files are under the same prefix, for example `.../pqc_profile/profile-report.json`.

> **Note:** The bucket is a public static website. Anyone with the URL can read the report, which lists host names, crypto policies, and certificate details. Turn off S3 publishing if that is not acceptable for your hosts.

### Turn off S3 publishing

Set `pqc_publish_s3` to `false`, either with the survey prompt or as an extra var (`-e pqc_publish_s3=false` when running the playbook with `ansible-playbook` or `ansible-navigator`). The scan and qualification still run, and the publish play ends before it makes any AWS calls. The AWS credential can stay on the template. It is not used.

Without S3, the report files are written to `pqc_report_dir` (default `/tmp/pqc-reports`) on the execution node, and on Automation Controller they are removed when the job ends. You still get:

- The per-host readiness scores and per-profile verdicts in the job output.
- The `pqc_verdicts`, `pqc_profile_report_html`, and `pqc_profile_report_json` job artifacts.

To keep a browsable copy without S3, set the upstream `pqc_report_host` variable to an inventory host. The upstream playbook then copies the report to that host and serves it with nginx on port 8080 (`pqc_report_server_port`). That host is not scanned. The Deploy Cloud Stack security group does not open port 8080, so open it yourself if you use a cloud stack host.

## How it works

1. **Validate the limit**: checks that the limit includes `localhost` and at least one host to scan.
2. **Read cryptographic posture** (`pqc.ansible.crypto_posture_snapshot`): collects crypto policies, SSH, TLS, certificates, keystores, and OpenSSL runtime data from each host in the limit.
3. **Score each host**: normalizes the findings and writes a CBOM for each host on the execution node.
4. **Judge the CBOMs**: qualifies each CBOM against each framework profile and builds `profile-report.html` and `profile-report.json`.
5. **Publish** (`demo.cloud.build_report_s3`): uploads the report to S3 as described in [Reporting](#reporting). Skipped when `pqc_publish_s3` is `false`.

## Optional extra vars

You can add these variables to the job template's extra vars:

| Variable | Description | Default |
|----------|-------------|---------|
| `pqc_publish_s3` | Publish the report to the S3 report bucket. Also set by the survey prompt. | `true` |
| `pqc_profiles` | Profile ids to check against, as a list or a comma-separated string: `nist-ir-8547`, `nist-ir-8547-high-impact`, `cnsa-2.0`, `bsi-tr-02102-1`, `eu-pqc-high-risk`, `pci-dss-12.3.3` | All six |
| `pqc_as_of` | ISO date used for every profile verdict | Each CBOM's timestamp |
| `pqc_write_asset_report` | Also write a remediation report for each host under `remediation/` | `false` |
| `pqc_report_dir` | Directory on the execution node for CBOMs and reports | `/tmp/pqc-reports` |
| `pqc_report_host` | Inventory host that serves the report with nginx on port 8080. See [Turn off S3 publishing](#turn-off-s3-publishing). | unset |

## Related demos

| Demo | Description |
|------|-------------|
| 🚀 [Deploy Cloud Stack in AWS](../../cloud/docs/deploy-cloud-stack.md) | Deploy the hosts to scan and publish the VPC report that creates the S3 report bucket |
| 📊 [AWS VPC Report](../../cloud/docs/cloud-vpc-report.md) | Publishes the VPC report to the root of the same S3 bucket |
