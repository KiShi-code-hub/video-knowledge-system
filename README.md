# Video Knowledge System

A video analysis tool that extracts knowledge from video links using AI-powered analysis.

## Features

- Input video links from various platforms
- AI-powered content analysis and question answering
- Local storage with SQLite + Markdown
- Concurrent AI agent processing

## Tech Stack

- Frontend: Streamlit (single-file web interface)
- AI Service: DeepSeek / MiniMax API
- Storage: SQLite (metadata) + Markdown (outputs)
- Deployment: Local single-machine

## Quick Start

### Install

`ash
pip install -r requirements.txt
`

### Configure

Copy and edit config file to set your API keys.

### Run

`ash
streamlit run main_app.py --server.port 9000
`

## Project Structure

`
.
├── main_app.py                  Streamlit entry point
├── app/core/config.py           Global configuration
├── app/storage/                 Storage & persistence
├── app/agents/                  AI analysis agents
├── services/                    Third-party API wrappers
├── requirements.txt             Python dependencies
└── run.bat                      Windows start script
`

## Build

`ash
python build_entry.py
`
