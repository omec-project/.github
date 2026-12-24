<!--
SPDX-FileCopyrightText: 2025 Intel Corporation

SPDX-License-Identifier: Apache-2.0
-->

# Aether SD-Core: open source 5G core

Aether SD-Core is an open source, cloud native 5G core for private 5G networks.
It is based on the 3GPP Release 18 specifications, implements a
[subset of them](https://docs.sd-core.aetherproject.org/overview/3gpp-compliance-5g.html),
and is deployed on Kubernetes with Helm.

SD-Core is the mobile core of [Aether](https://aetherproject.org/), a Linux
Foundation project that also includes the O-RAN based
[Aether Near-RT RIC](https://aetherproject.org/sd-ran/) (formerly SD-RAN). You can
run it as part of Aether, on its own, or use individual components in your own design.

**[Quick start](https://docs.aetherproject.org/onramp/start.html)** |
**[Documentation](https://docs.sd-core.aetherproject.org/)** |
**[Deployment guide](https://docs.sd-core.aetherproject.org/deployment/deployment5G.html)** |
**[Website](https://aetherproject.org/sd-core/)**

## Architecture

![Aether SD-Core architecture: the 5G control plane functions share a service-based interface (SBI); the SMF controls the UPF over N4, and the UPF connects the gNB over N3 to data networks over N6](architecture.svg)

The control plane (AMF, SMF and the other network functions) manages devices,
sessions and policies. The UPF carries user traffic, and one control plane can
manage many UPFs across edge sites.

## Repositories

| Area | Repositories |
|---|---|
| Deployment | [sdcore-helm-charts](https://github.com/omec-project/sdcore-helm-charts) |
| Access and sessions | [amf](https://github.com/omec-project/amf), [smf](https://github.com/omec-project/smf), [n3iwf](https://github.com/omec-project/n3iwf) |
| Subscribers and authentication | [ausf](https://github.com/omec-project/ausf), [udm](https://github.com/omec-project/udm), [udr](https://github.com/omec-project/udr) |
| Policy, slicing and discovery | [pcf](https://github.com/omec-project/pcf), [nssf](https://github.com/omec-project/nssf), [nrf](https://github.com/omec-project/nrf), [af](https://github.com/omec-project/af) |
| User plane | [upf](https://github.com/omec-project/upf) |
| Configuration | [webconsole](https://github.com/omec-project/webconsole), [simapp](https://github.com/omec-project/simapp) |
| Scaling and metrics | [sctplb](https://github.com/omec-project/sctplb), [upfadapter](https://github.com/omec-project/upfadapter), [metricfunc](https://github.com/omec-project/metricfunc) |
| Testing | [gnbsim](https://github.com/omec-project/gnbsim), [pfcpsim](https://github.com/omec-project/pfcpsim) |
| Go libraries | [openapi](https://github.com/omec-project/openapi), [nas](https://github.com/omec-project/nas), [ngap](https://github.com/omec-project/ngap), [util](https://github.com/omec-project/util) |
| Documentation | [sdcore-docs](https://github.com/omec-project/sdcore-docs) |

To deploy the whole platform, including Kubernetes and a choice of RANs, use
[Aether OnRamp](https://github.com/opennetworkinglab/aether-onramp).

## Get involved

- **Ask a question:** join the `#sdcore-dev` channel in the
  [Aether Community Slack](https://aether5g-project.slack.com/).
- **Report a problem or propose a change:** open an issue or a pull request in the
  repository it belongs to.
- **Follow announcements:** subscribe to the
  [Aether mailing list](https://lists.aetherproject.org/g/announce).
