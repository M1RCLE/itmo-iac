# Repository Guidelines

## Project Structure

The root contains the ITMO exam brief, `Инфраструктура_как_код_требования_для_экз_проекта.pdf`. It defines two deliverables: a working Kubernetes deployment on cloud VMs and a versioned revision that changes VM resources and users.

As you add the implementation, use `terraform/` for VM definitions, `ansible/` for host configuration, `app/` for application source and its Dockerfile, and `k8s/` for the Deployment manifest. Keep application tests alongside the source and put the exam report and screenshots in `docs/`. These are suggested locations for the initial implementation.

## Development Commands

Build scripts and a test runner have yet to be added. With the suggested directories in place, run these checks from the repository root:

- `terraform fmt -check -recursive terraform/` checks Terraform formatting. Run `terraform -chdir=terraform init` before `terraform -chdir=terraform validate` to install the providers needed for validation.
- `ansible-playbook --syntax-check -i ansible/inventory.yml ansible/site.yml` checks playbook syntax. Substitute the inventory and playbook names used by the implementation.
- `docker build -t exam-app:local app/` builds the application image. Use the same image name and tag in the Deployment and make the image available to each worker.

## Style and Verification

Use `terraform fmt` for HCL and two-space indentation for YAML. Keep Kubernetes label names and values consistent across the Deployment selector and pod template.

For each infrastructure revision, capture `kubectl get nodes` showing a Ready control-plane node and at least one Ready worker. Check rollout status and exercise the application endpoint. On every node, verify that both `developer` and `admin` can run Docker and the intended Kubernetes commands without `sudo`.

## Commits and Pull Requests

This directory has no Git history to establish a commit convention. Use short imperative subjects such as `Increase worker memory`. Commit the working baseline before changing CPU, RAM, or users so reviewers can reproduce both versions. In the pull request, identify the revisions, summarize the changes, and link the report with screenshots for each deployment. Keep credentials, private keys, and Terraform state out of Git.
