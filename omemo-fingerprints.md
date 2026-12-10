---
layout: standalone-page
title: OMEMO Fingerprints
description: >
  Alex Gude's OMEMO fingerprints and QR codes for secure messaging.
sidebar_include: false
date: 2025-07-02
omemo_fingerprints:
  - device_name: Android Conversations
    fingerprint: f784fe0f a40cf355 7d417976 8ed5a040 2dc08dfd 4886dae0 ff75a232 a29d9848
    qr_code: /files/omemo/android-omemo-qr.png
  - device_name: Linux Desktop Gajim
    fingerprint: 3937481a 47924f9f 70bebdc8 d7668596 c5ab7de1 e1e75d18 7cc10999 f57f895c
    qr_code: /files/omemo/linux-omemo-qr.png
  - device_name: Windows Desktop Gajim (Up to 2025)
    fingerprint: d80474d0 fbe7cf2e 25e87b1b 1e2cf7b5 6fc9be8d eb3bd07a 91b8b92d e5cc4536
    qr_code: /files/omemo/windows-omemo-qr.png
  - device_name: Windows Desktop Gajim (2025)
    fingerprint: 76e76e2a c0d5362b f16b878d f1a02edb c34517ea 9c15ab7f fa6a3609 c13ce916
    qr_code: null
  - device_name: Windows Desktop Gajim (2026+)
    fingerprint: 67c3b428 cffb3b42 bf29c055 ce8b784b 5c5917d5 33abaf90 41463cd6 bcff6e6f
    qr_code: /files/omemo/windows-omemo-qr-2026.png
  - device_name: Linux MacBook Gajim
    fingerprint: 11945359 c40ecf1e f76450b9 73831322 c332a606 97d9415a f95c9f1b 63880f5f
    qr_code: /files/omemo/linux-max-omemo-qr.png

  - device_name: MacBook Air Gajim
    fingerprint: 244d6fcd bce4f2a4 6ef46177 6cec428c 7dbedebd 546be81e 6e54007d caba3265
    qr_code: /files/omemo/mac-omemo-qr.png
---

Below are my OMEMO fingerprints and their corresponding QR codes (where
available) for secure messaging as of <time datetime="{{ page.date |
date_to_xmlschema }}">{{ page.date | date: "%B %-d, %Y" }}</time>. These
fingerprints are used to verify the identity of my devices in end-to-end
encrypted communication.

{% for device in page.omemo_fingerprints %}

## {{ device.device_name }}

**Fingerprint:** `{{ device.fingerprint }}`

  {% if device.qr_code %}
**QR Code:** ![{{ device.device_name }} OMEMO QR Code]({{ device.qr_code }}){: .omemo-qr-code }
  {% else %}
**QR Code:** _No QR code available for this device._
  {% endif %}

{% endfor %}
