# PACS Deployment – Orthanc, OHIF, and DCMTK

## Overview

Deployed a local medical imaging environment to learn DICOM communication, PACS administration, and diagnostic image viewing.

## Components

| Component | Purpose |
|---|---|
| Orthanc | DICOM server and PACS |
| OHIF Viewer | Browser-based medical imaging viewer |
| DCMTK 3.6.7 | DICOM command-line tools |
| Docker Compose | Container deployment |

## Architecture

- Orthanc deployed using Docker Compose.
- OHIF and DICOMweb plugins enabled within Orthanc.
- Persistent Docker volume for imaging studies.
- DCMTK installed on Debian 12 inside Proxmox CT104.

## Network Services

| Port | Protocol | Purpose |
|---|---|---|
| 8042 | HTTP | Orthanc web interface and OHIF |
| 4242 | DICOM | DICOM network communication |

Services are intended for private LAN access only.

## Security

- Orthanc HTTP authentication enabled.
- Generated administrator password stored in a local `.env` file.
- Credentials excluded from Git.
- No public internet exposure intended.
- Synthetic data only.

## DICOM Testing

### C-ECHO

Command:

`echoscu -v -aec ORTHANC 127.0.0.1 4242`

Result: Association accepted and C-ECHO response returned successfully.

### Synthetic Image Generation

- Generated a 256 × 256 grayscale phantom image using Python and Pillow.
- Converted the JPEG image to DICOM using `img2dcm`.
- Synthetic Patient ID: DEMO-001
- Synthetic Patient Name: DEMO^PATIENT
- Study Description: Synthetic Imaging Phantom
- Modality: OT

### C-STORE

Used DCMTK `storescu` to transmit the DICOM image to Orthanc.

Result: Image successfully stored after resolving a transfer syntax compatibility issue using `-xy`.

### OHIF Validation

- Confirmed the synthetic study appeared in OHIF.
- Opened the study.
- Verified the image rendered successfully.

## Skills Demonstrated

- Docker Compose deployment
- PACS configuration
- DICOM C-ECHO and C-STORE
- DICOM transfer syntax troubleshooting
- Orthanc administration
- OHIF imaging workflows
- Linux package management
- Synthetic DICOM image generation

## Limitations

This is an educational homelab, not a production clinical environment. It is not HIPAA compliant and contains no real patient information.

The synthetic PACS patient is not yet linked to an OpenEMR patient.
