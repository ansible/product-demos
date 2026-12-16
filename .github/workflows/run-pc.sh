#!/bin/bash -x

# should no longer need this
#dnf install git-lfs -y

PYTHON_VARIANT="${USE_PYTHON:-python3.12}"
PATH="$PATH:$HOME/.local/bin"

# install pip
eval "${PYTHON_VARIANT} -m pip install --user --upgrade pip"

# try to fix 2.4 incompatibility
eval "${PYTHON_VARIANT} -m pip install --user --upgrade setuptools wheel twine check-wheel-contents"

# install pre-commit
eval "${PYTHON_VARIANT} -m pip install --user pre-commit"

# view pip packages
eval "${PYTHON_VARIANT} -m pip freeze --local"

# fix permissions on directory
git config --global --add safe.directory $(pwd)

# ansible-lint syntax-check resolves import_playbook against collections on disk.
# Keep this in sync with execution_environments/requirements-*.yml when the pin moves,
# so CI still passes if the workflow EE image lags the requirements file.
PQC_ANSIBLE_REF="${PQC_ANSIBLE_REF:-3e0c89a9c07148d066429f07df91219cbb99fee4}"
ansible-galaxy collection install \
  "git+https://github.com/ansible-tmm/pqc.ansible.git,${PQC_ANSIBLE_REF}" \
  -p collections \
  --force

# run pre-commit
pre-commit run --config $(pwd)/.pre-commit-gh.yml --show-diff-on-failure --color=always
