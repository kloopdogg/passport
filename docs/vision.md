# Passport Program — Vision

## Overview

The Passport Program is a gamified growth initiative for offshore software architects. Participants earn "stamps" as they work across different products, teams, technologies, and project types — building well-rounded engineers who have genuine breadth of experience and feel genuine excitement about exploring new territory.

The metaphor is a physical passport: a personal record of everywhere you've been, with stamps that prove it.

---

## What Gets Stamped

### Teams & Products
Stamps for embedding with each distinct product team or business unit. Working on a feature, fixing a bug, or contributing meaningfully to a sprint counts.

Examples: `Payments Team`, `Mobile App`, `Data Platform`, `Infrastructure`, `Growth`

### Technologies & Stacks
Stamps for demonstrating working proficiency in a language, framework, database, or cloud service — verified by a shipped contribution, not just exposure.

Examples: `React`, `Go`, `PostgreSQL`, `Kafka`, `AWS Lambda`, `Terraform`, `GraphQL`

### Project Types
Stamps for working on different categories of engineering work, regardless of team.

Examples: `Greenfield Feature`, `Legacy Rescue`, `Performance Optimization`, `Security Hardening`, `Data Pipeline`, `API Design`, `Infrastructure as Code`

### Milestone Stamps
One-time stamps for first-ever achievements. These mark meaningful career moments.

Examples:
- First PR merged
- First production deploy
- First on-call shift
- First architecture decision record (ADR) authored
- First bug caught in code review (as reviewer)
- First feature shipped end-to-end solo

### Collaboration Stamps
Stamps for cross-functional and interpersonal contributions.

Examples: `Paired with a Senior Engineer`, `Presented in Sprint Review`, `Wrote a Design Doc`, `Mentored Another Engineer`, `Led a Postmortem`

### Rare / Special Stamps
High-prestige stamps awarded by managers for exceptional or unusual contributions.

Examples: `Fixed a P0 Incident`, `Shipped Under a Deadline`, `Contributed to OSS`, `Interviewed a Candidate`

---

## How Stamps Are Awarded

### Hybrid Model
- **Manager approval**: A manager or tech lead reviews and approves the candidate stamp. No stamp is awarded without a human confirming the contribution was meaningful.

---

## UI & Gamification

### The Passport Book
The primary UI is a digital passport — a booklet with pages organized by stamp category. Each stamp has a distinct visual design (ink-stamp aesthetic, unique color per team or category). The book feels personal and collectable.

### Explorer Tiers
As participants accumulate stamps, they advance through named tiers:

| Tier | Name | Description |
|------|------|-------------|
| 1 | Newcomer | Just arrived |
| 2 | Traveler | First stamps earned |
| 3 | Explorer | Multiple teams or stacks |
| 4 | Adventurer | Breadth across categories |
| 5 | Pathfinder | Rare stamps + deep expertise |
| 6 | Architect | Fully well-rounded; the benchmark |

### Cohort Feed
A live feed showing recent stamp awards across the participant cohort — "Alex just earned the Kafka stamp", "Jordan got their first production deploy." Creates social momentum and friendly awareness without a competitive leaderboard.

### Progress Bars & Goals
Each category shows progress toward the next stamp or tier. Clear, visible goals motivate next steps.

### Shareable Passport Card
A generated summary card (PNG or PDF) showing a participant's stamps — shareable in Slack, LinkedIn, or printed for a wall. A physical artifact for a real achievement.

### Manager Dashboard
Admins and managers see a cohort overview: who has what stamps, who is overdue for rotation, which teams/stacks are underrepresented in the cohort. Supports program health and rotation planning.

---

## Goals & Success Metrics

- **Breadth**: Every architect has stamps across at least 3 teams and 5 technologies within their first year.
- **Engagement**: Participants proactively seek new stamp opportunities, not just assigned rotations.
- **Retention**: Engineers in the program feel invested in their growth trajectory.
- **Quality signal**: Stamps are a credible, human-verified record of real contributions — not just checkboxes.

---

## Decisions

**Stamp revocation**: Managers can revoke a stamp with a required written reason. The action is logged in audit history. No notification is sent to the participant.

**Stamp expiration**: Stamps do not expire. A stamp is a permanent record of a real contribution.

**Performance reviews & compensation**: The program has no integration with reviews or comp. Its sole purpose is to gamify excitement for working on new things. Responsibility for stamp acquisition sits with the manager — they place architects into tasks and rotations that create stamp opportunities.

**Program ownership**: Engineering leadership owns and operates the program. Stamp categories are configured once at setup. Architects are added as they join. When a task is completed, the manager awards the stamp and records a verifier — the name of the person who contacted the manager to confirm the stamp was earned.

**Visibility**: Managers see a dashboard of all their architect employees and their full passport state. Architects see only their own passport.
