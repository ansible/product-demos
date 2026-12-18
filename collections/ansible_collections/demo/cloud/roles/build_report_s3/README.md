# demo.cloud.build_report_s3

Create (or update) an S3 bucket configured as a static website, sync a local report directory into it, and publish an `index.html`, for AWS cloud demo reports hosted directly on S3 instead of a VM.

```yaml
- name: Load report to host on AWS S3
  ansible.builtin.include_role:
    name: demo.cloud.build_report_s3
  when: inventory_hostname == 'localhost'
```

Run after `demo.cloud.retrieve_info` and `demo.cloud.template` have rendered `index.html` in `playbook_dir`. The bucket policy is rendered from `templates/policy.json` to allow public read access to the website content.

Repo playbooks: [`cloud/cloud_report.yml`](../../../../../../cloud/cloud_report.yml) (bucket root) and [`linux/pqc_discover_and_qualify.yml`](../../../../../../linux/pqc_discover_and_qualify.yml) (`pqc_profile/` prefix).

## Requirements

- ansible-core >= 2.16.0
- Target: `localhost`
- `amazon.aws` collection (`aws_caller_info`, `s3_bucket`, `s3_object`, `s3_object_info`)
- `community.aws` collection (`s3_website`, `s3_sync`)
- AWS credentials with permission to create/configure S3 buckets and objects

## Role Variables

Defaults live in `defaults/main.yml`.

| Variable | Default | Description |
| --- | --- | --- |
| `reports_aws_bucket_name` | `reports-pd-<AWS account ID>` (resolved at runtime) | S3 bucket created/configured as a static website |
| `reports_aws_region` | `us-east-1` | AWS region for the bucket |
| `reports_aws_key_prefix` | `""` | S3 key prefix (folder) to publish under, for example `pqc_profile`. Empty publishes to the bucket root, where the VPC report lives. |
| `reports_aws_files_dir` | `{{ playbook_dir }}/files` | Local directory synced into the bucket under the prefix |
| `reports_aws_index_src` | `{{ playbook_dir }}/index.html` | Local file uploaded as `<prefix>/index.html` |

The role sets `reports_aws_report_url` to the website URL of `<prefix>/index.html`, using the `s3-website.<region>` endpoint form, which resolves in every region. The older `s3-website-<region>` form does not exist in newer regions such as `us-east-2`. Callers should always set `reports_aws_region` to the region where the bucket was created. The default `us-east-1` only fits buckets created there. Sync uses checksums and `index.html` is uploaded only when it differs, so reruns with unchanged content make no changes. Keys outside the prefix are never modified or deleted.

## Entry points

| Entry point | Description |
| --- | --- |
| `main` (default) | Create the report bucket (public-read policy from `templates/policy.json`), enable static website hosting, sync `reports_aws_files_dir` and upload `reports_aws_index_src` as `index.html` under `reports_aws_key_prefix`, and print the website URL. |

## License

GPL-3.0-or-later

## Authors and Acknowledgments

- Ansible Product Demos -- maintained as part of [`demo.cloud`](../../README.md) for the AWS cloud reporting demos in this repository.
