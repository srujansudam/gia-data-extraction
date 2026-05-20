# Client VM Operator Runbook

## 1. Purpose

This document explains how to run and maintain the GIA Data Extraction package on the client-provided Windows VM.

The package extracts data from configured sources, transforms it into the Internal Audit target data model, and loads it into the local encrypted SQLite database used by the Internal Audit analytics application.

The client VM package is designed to run without installing Python.

## 2. Package contents

The client VM package should contain the following folder structure:

```text
GiaDataExtraction/
  gia-data-extraction.exe
  config/
  docs/
  deployment/
  templates/
  data_extraction/sql/
  logs/
  logs/run_summaries/
  rejected_records/
  data/
  exports/