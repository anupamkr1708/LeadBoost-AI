## LeadBoost AI
## Intelligent Lead Discovery, Enrichment & Outreach Platform

LeadBoost AI is a production-grade, full-stack lead intelligence system that discovers, enriches, scores, and generates outreach messages for business leads using JavaScript-aware web scraping, deterministic heuristics, and LLM-assisted enrichment.

Built to reflect real-world lead intelligence platforms (Apollo, ZoomInfo, Clearbit) while remaining explainable, honest, and extensible.

## Project Overview

## LeadBoost AI automates the complete lead workflow:

Discover companies from URLs

Scrape real website signals using a JS runtime (Playwright)
Enrich company data using heuristics and optional LLMs
Validate & generate business emails
Score leads deterministically
Generate personalized outreach messages
Visualize results in a modern React UI

# This project is ideal for:

Sales teams
Growth teams
Founders
AI engineers building agentic pipelines
Recruiters evaluating real-world AI systems

## Core Design Philosophy

No hallucination – low-signal pages are handled explicitly
Pipeline safety – no step overwrites upstream data
Explainability first – every decision has metadata
Modern web aware – JavaScript-rendered sites are handled correctly
Production realism – bot-protected sites are not faked

## System Architecture
┌────────────────────┐
│   React Frontend   │
│   (Vite + Tailwind)│
│   Port: 5173       │
└─────────▲──────────┘
          │ REST API
┌─────────┴──────────┐
│  FastAPI Backend   │
│  Port: 8000        │
│                    │
│ ┌───────────────┐ │
│ │ Orchestrator  │ │  ← Pipeline controller
│ └──────▲────────┘ │
│        │           │
│ ┌──────┴────────┐ │
│ │ JS Scraper     │ │  ← Playwright runtime
│ ├───────────────┤ │
│ │ Email Validator│ │
│ ├───────────────┤ │
│ │ Enrichment     │ │  ← Heuristic + LLM
│ ├───────────────┤ │
│ │ Lead Scorer    │ │
│ ├───────────────┤ │
│ │ Messenger      │ │
│ └───────────────┘ │
└────────────────────┘

# Tech Stack
# Backend

Python 3.10+
FastAPI – REST API
Uvicorn – ASGI server
Playwright – JavaScript-aware scraping
LangChain + Groq – LLM enrichment
AsyncIO + ThreadPoolExecutor – parallel execution
Pydantic – data validation

# Frontend

React (Vite)
Tailwind CSS
Custom Hooks & Components
Fetch/Axios API client

## Enrichment Strategy

## 1️⃣ Heuristic Enrichment (Primary)

Keyword-based industry inference
Employee & revenue band estimation
Fully deterministic & explainable

## 2️⃣ LLM Enrichment (Fallback)

Triggered only when heuristic confidence is low
Uses structured JSON prompts
Low temperature for consistency
Groq-powered for fast inference

## Lead Scoring

Leads are scored based on:

Industry relevance
Company size indicators
Email confidence
Scrape confidence
Enrichment confidence
Each score includes a transparent breakdown.

## Outreach Message Generation

Context-aware messaging
Industry-aware tone
Styles: professional, friendly, short
Safe fallback when data is sparse