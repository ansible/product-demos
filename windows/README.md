# Windows Demos

## Table of Contents
- [Windows Demos](#windows-demos)
  - [Table of Contents](#table-of-contents)
  - [About These Demos](#about-these-demos)
    - [Known Issues](#known-issues)
    - [Jobs](#jobs)
    - [Workflows](#workflows)
  - [Suggested Usage](#suggested-usage)
  - [Connecting to Windows Hosts \[credssp\]](#connecting-to-windows-hosts-credssp)
    - [Testing with RDP](#testing-with-rdp)
  - [Connecting to Windows Hosts \[kerberos\]](#connecting-to-windows-hosts-kerberos)
    - [Ad-hoc Jobs](#ad-hoc-jobs)
    - [Troubleshooting](#troubleshooting)

## About These Demos
This category of demos shows examples of Windows Server operations and management with Ansible Automation Platform. The list of demos can be found below. See the [Suggested Usage](#suggested-usage) section of this document for recommendations on how to best use these demos.

### Known Issues
We are currently investigating an intermittent connectivity issue related to the credentials for Windows hosts. If encountered, re-provision your demo environment. You can track the issue and related work [here](https://github.com/ansible/product-demos/issues/176).

### Workflows

| Workflow | Description |
|----------|-------------|
| [**Setup Active Directory Domain**](docs/windows-setup-ad-domain.md) | One-click workflow to provision a domain controller and two domain-joined Windows hosts in AWS, including Kerberos validation. |
| [**Destroy Active Directory Domain**](docs/windows-destroy-ad-domain.md) | Tear down the domain controller and both domain-joined hosts created by Setup, reset Kerberos and AD LDAP credentials, and delete the keypair and VPC. |

### Jobs

| Job Template | Description |
|--------------|-------------|
| [**Install IIS**](docs/windows-install-iis.md) | Install the IIS web server feature with a configurable index.html page. |
| [**Patching**](docs/windows-patching.md) | Apply Windows updates by category (Security, Critical, Service Packs, etc.) with optional reboot control. |
| [**Rollback**](docs/windows-rollback.md) | Rollback a Windows deployment or clean up resources with a custom message. |
| [**Test Connectivity**](docs/windows-test-connectivity.md) | Verify WinRM connectivity to Windows hosts. |
| [**Chocolatey Install Multiple**](docs/windows-chocolatey-multiple.md) | Install multiple packages using the Chocolatey package manager and verify versions. |
| [**Chocolatey Install Specific**](docs/windows-chocolatey-specific.md) | Install a single named package using the Chocolatey package manager. |
| [**Run PowerShell**](docs/windows-run-powershell.md) | Run an arbitrary PowerShell script on Windows hosts (default: retrieve running services). |
| [**Run PowerShell (Kerberos)**](docs/windows-run-powershell-kerberos.md) | Run a PowerShell script on domain-joined Windows hosts using Kerberos authentication. |
| [**Query Services**](docs/windows-query-services.md) | Run a PowerShell script from source control to query running or stopped services. |
| [**Configure Password Requirements**](docs/windows-password-requirements.md) | Configure password complexity requirements using PowerShell Desired State Configuration (DSC). |
| [**AD — Create Domain**](docs/windows-ad-create-domain.md) | Create a new Active Directory domain on a Windows server. |
| [**AD — Join Domain**](docs/windows-ad-join-domain.md) | Join a Windows computer to an existing Active Directory domain. |
| [**AD — New User**](docs/windows-ad-new-user.md) | Helpdesk portal to create a new user in Active Directory with full contact details. |
| [**DISA STIG**](docs/windows-disa-stig.md) | Apply Windows Server DISA STIG security hardening configuration. |

## Suggested Usage

**Setup Active Directory Domain** - One-click domain setup, infrastructure included.

**WINDOWS / Create Active Directory Domain** - This job can take some time to complete. It is recommended to run ahead of time if you would like to demo creating a helpdesk user.

**WINDOWS / Helpdesk new user portal** - This job is dependent on the Create Active Directory Domain completing before users can be created.

**WINDOWS / Join Active Directory Domain** - This job is dependent on the Create Active Directory Domain completing before computers can be joined.

## Connecting to Windows Hosts \[credssp\]

The provided template for provisioning VMs in AWS supports a few blueprints, notably [windows_core](../cloud/blueprints/windows_core.yml) and [windows_full](../cloud/blueprints/windows_full.yml). The windows blueprints both rely on the [aws_windows_userdata](../collections/ansible_collections/demo/cloud/roles/aws/templates/aws_windows_userdata.j2) script which configures a user with Administrator privileges. By default, the Demo Credential is used to inject a password for `ec2-user`.

⚠️ When using Ansible Product Demos on demo.redhat.com,<br>
the image below demonstrates where you can locate the Demo Credential password:<br>
![Windows VM Password](../.github/images/windows_vm_password.png)

### Testing with RDP

In the AWS Console, you can follow the steps below to download an RDP configuration for your Windows host:

1. Navigate to the EC2 Dashboard
2. Navigate to Instances
3. Click on the desired Instance ID
4. Click the button to **Connect**
5. Select the **RDP client** tab
6. Click the button to **Download remote desktop file**
7. Use a local RDP client to open the file and connect<br>
   _Note: the configuration will default to using Administrator as the username, replace with ec2-user_

## Connecting to Windows Hosts \[kerberos\]

In order to demonstrate using Kerberos for connecting to Windows hosts, you must first run the [**Setup Active Directory Domain**](setup_domain_workflow.md) Workflow. One of the final nodes in the workflow, **Kerberos Validation**, leverages Kerberos to connect to each host joined to the domain.

_In the demo environment, our Ansible Automation Platform execution plane does not have discovery or DNS resolution configured for the Domain Controller, so we supply the public ip address for the kdc input in our custom Credential Type. This is NOT recommended for production._

### Ad-hoc Jobs

_Assumes Setup Active Directory Domain Workflow has been run._

During setup, a Job Template called **WINDOWS / Run PowerShell / Kerberos** is created based on the [powershell_script](powershell_script.yml) playbook. The limit is set to kerberos, a group created by the dynamic inventory source attached to **Demo Inventory**. The group variables defined for kerberos, combined with the custom Credential Type attached to this Job Template, will set the appropriate connection variables and krb5.conf to connect via Kerberos and run a PowerShell script on each host.

### Troubleshooting

- If you encounter "no hosts matched", then you have not run the **Setup Active Directory Domain** Workflow. Examine the Demo Inventory and review the kerberos group. There should be 3 hosts - dc01, winston, and winthrop.
- If you receive an error similar to `cannot find kdc for realm`, then you have an invalid **Kerberos Credential**. Ensure the kdc input matches the public ip address of your dc01 virtual machine.
  - The deployed ec2 instances do not have reserved ip addresses. If the dc01 instance is restarted for any reason, then you will likely observe this issue which can be resolved by updating the kdc input to match the new public ip address.
