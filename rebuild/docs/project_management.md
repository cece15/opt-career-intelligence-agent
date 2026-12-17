# Project management

## Process
Planned: Agile with a Kanban board, a work-in-progress limit of two items, and a review at each course checkpoint. In practice the requirement-with-test pairing was kept, but the board, weekly effort log and cycle-time measurement were not (SC-5). One practice from the V-Model: each requirement is written with the test that verifies it.

## Work breakdown structure, estimates and status

Estimates are in hours. Actual hours are given only where they were measured; earlier hours were not logged, and the report says so rather than reconstructing them.

| WBS | Work package | Estimate (h) | Planned window | Status and actual |
|---|---|---|---|---|
| 1 | Proposal | 4 | by 24 Sep | Done 24 Sep (submitted 8:11 PM) |
| 2.1 | Requirements v1 (FR/NFR with acceptance criteria) | 4 | 25 Sep–15 Oct | Drafted by 22 Oct; baselined 17 Dec |
| 2.2 | Use case model | 2 | 25 Sep–15 Oct | Drafted by 22 Oct; redrawn 17 Dec |
| 2.3 | Prototype defect audit | 3 | 25 Sep–15 Oct | Done 17 Dec, measured on the real file |
| 2.4 | Traceability matrix | 2 | 25 Sep–15 Oct | Done 17 Dec |
| 3.1 | Architecture and sequence diagrams | 3 | 16 Oct–5 Nov | Drafted by 22 Oct; final 17 Dec |
| 3.2 | Data model and ADRs 001–004 | 3 | 16 Oct–5 Nov | Drafted by 22 Oct; final 17 Dec |
| 4.1 | Adapter, Normalizer, Repository | 6 | 6–30 Nov | Done 17 Dec |
| 4.2 | Engine, Router, parsers, Composer | 6 | 6–30 Nov | Done 17 Dec |
| 4.3 | Web interface | 2 | 6–30 Nov | Done 17 Dec |
| 4.4 | Tests and CI | 5 | 6–30 Nov | Done 17 Dec (68 tests) |
| 4.5 | Accuracy evaluation | 6 | 6–30 Nov | Done 17 Dec (recount + sample of 50) |
| 5 | Progress presentation | 3 | 22 Oct | Done 22 Oct |
| 6 | Final report, slides, video | 6 | 1–17 Dec | Done 17 Dec |
| | Total | 55 | | |

The audit, traceability and build work packages (2.3, 2.4, 4.x) ran on 17 December in one focused session, with AI pair-programming assistance (Claude) under my direction. This was possible because the proposal and the October deck had already settled the requirements and design, the real USCIS file was already in the repository, and the assistant wrote code to the design while I made the decisions and checked the results. Effort hours were not logged at any stage, so estimates cannot be compared with actuals.

## Schedule variance
The proposal planned Phase 1 to close on 15 October. At the 22 October checkpoint it was two weeks late, and the revised plan moved Build and Verify to 9 November–4 December. That plan was not met either: the build moved to 17 December. A second slip should have triggered a replan with a protected build window, and it did not. This is the main project-management lesson (see the final report).

## Tracking
Progress is tracked in `docs/backlog.md`, which lists every backlog item with its status and date. The rebuild itself was committed on 17 December.
