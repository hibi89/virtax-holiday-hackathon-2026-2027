# LOWTIDE

**IL LABS · [virtax holiday hackathon](https://virtax.dev/hackathon/) · 2026–2027**

[Watch or download the 88-second demo](https://github.com/hibi89/virtax-holiday-hackathon-2026-2027/releases/tag/v1.0.0) · English captions · AI-generated narration by IL LABS VOICE using Supertonic 3.

Two networks are named **preview-42**. One expired an hour ago. The other still has two hours left. Which one would you delete?

LOWTIDE reviews temporary networks by their full virtax IDs. If a teammate puts a hold on any candidate after review, LOWTIDE checks the whole plan before removing the first network. In this run, that meant stopping with **zero deletions**.

![An outdated two-network plan is blocked after a hold is added](evidence/4-stale.png)

## What we built during the hackathon

We built the local controller harness, the lease policy and review protocol, a browser dashboard, an integration test and a downloadable receipt. The upstream [virtax v0.1.22 release](https://github.com/boxd-sh/virtax/releases/tag/v0.1.22) supplies the controller and CLI. No upstream binaries are bundled.

| Operation | Implementation |
| --- | --- |
| Start the lab | [lab.py](lab.py) runs a temporary controller and authenticates the CLI in an isolated namespace. |
| Review | [engine.py](engine.py) reads the inventory with vx, filters by ownership, tags and expiry, then fingerprints each selected record. |
| Change the inventory | [index.html](index.html) lets the operator apply a hold through the [local service](app.py). This updates the actual network record. |
| Apply | A single-use token identifies the plan. The engine retrieves every candidate, checks each again just before removal, then compares the complete surviving ID set with its expectation. |

## Inspect the recorded run

The names and expiry times are example inputs. The IDs and operation results came from virtax. The diagram shows inventory, not physical topology.

| Network | ID suffix | At review | After a fresh plan |
| --- | --- | --- | --- |
| Atlas / preview-42 | 0d4ec2 | Expired | Removed |
| Orbit / preview-42 | 0dfac6 | Live | Retained |
| Lima / preview-17 | f9e987 | Expired, then put on hold | Retained |

[Inspect the full receipt](evidence/Receipt.json) · [See the final inventory](evidence/6-verified.png) · [Read the integration test](check.py)

Run `python3 verify_example.py` to check the saved example for internal consistency with Python alone. For a new live run, follow the steps below.

## Run the lab

Linux x86_64 with Python 3.10+, iproute2, util-linux, curl, tar and unprivileged user/network namespaces. Windows can use Python and WSL2 with an Ubuntu distribution named Ubuntu. Run the following in Linux or Ubuntu as an ordinary user. Use a new folder. Leave host settings intact if namespaces are unavailable.

    set -eu
    mkdir "$HOME/illabs-vx27"
    cd "$HOME/illabs-vx27"
    base=https://github.com/boxd-sh/virtax/releases/download/v0.1.22
    for f in virtax-server-linux-x86_64.tar.gz vx-linux-x86_64.tar.gz; do curl -fLO "$base/$f"; done
    echo 'a55eefccee148ed07e119a28fdd1fbd8ae40b559c36338682f77f7dcb7401238  virtax-server-linux-x86_64.tar.gz' | sha256sum -c -
    echo 'f1010c37c662b58f10f1ae00e3d026e8222ef6c8dff93525c416488fbd1cc272  vx-linux-x86_64.tar.gz' | sha256sum -c -
    tar xzf virtax-server-linux-x86_64.tar.gz ./bin/virtax-control
    tar xzf vx-linux-x86_64.tar.gz vx

From this source directory run python3 app.py (Windows PowerShell uses python app.py). Open http://127.0.0.1:8712/ using that exact host. Stop with Ctrl+C. Integration check from the source directory in Linux or WSL follows.

    unshare -rn python3 check.py

## Reproduce

1. Create demo leases and compare the two preview-42 IDs. Atlas has expired. Orbit is live.
2. Review leases. Atlas and Lima are eligible. The **Add hold** button tags the last candidate using vx network update.
3. Check & apply re-reads the original two candidates. The changed fingerprint stops this batch before any removal.
4. Review again and apply the remaining plan. Download the JSON receipt. Compare the full IDs against the initial list.
5. Reset lab discards all temporary state. Alternatively use New lease, wait for expiry and review again.

## Boundaries

The Python service starts a fresh virtax-control in a loopback-only namespace, authenticates vx with a temporary key, and uses network create/list/get/update/remove. It never accepts a target cluster. Only known IDs with the managed label, no tags and valid expired timestamps qualify. The browser receives a single-use plan token. The server serializes requests. Each removal is checked again and an unconfirmed result stops execution. This is a preflight safeguard, not an atomic transaction. A concurrent writer between check and remove could cause a race or partial application. The record is a local JSON report without an external signature. No VM, worker, packet routing, scheduled deletion, production deployment or cost reduction is demonstrated. Keep the HTTP service local to a trusted single-user machine.
