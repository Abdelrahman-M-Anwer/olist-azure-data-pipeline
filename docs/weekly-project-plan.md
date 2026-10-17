# Olist Platform Weekly Project Plan

**DEPI | Data Engineering Project** · Weekly project plan · 15 October 2026

> Delivery schedule from 15 October to 4 December 2026

This plan covers the e-commerce sales and seller analytics platform using the Brazilian E-Commerce Public Dataset and Marketing Funnel by Olist. It aligns weekly work with the dates in the supplied DEPI Project Documentation Guidelines. The first and final weeks are short to match the submission calendar.

## 1. Official milestones

| Deadline | Submission package |
|---|---|
| 16 October 2026 | Project Planning and Management, Literature Review and Requirements Gathering. |
| 6 November 2026 | System Analysis and Design. |
| 30 November 2026 | Implementation including source code and execution. |
| 4 December 2026 | Final Presentation, Testing and Reports. |

All documentation and source code will be maintained in GitHub. Each deadline will have a reviewed submission snapshot. Planning and design may be updated as evidence is collected, with changes recorded.

## 2. Weekly schedule overview

| Week | Dates | Main outcome |
|---|---|---|
| 1 | 15 to 16 Oct | Planning, initial review and requirements submitted. |
| 2 | 17 to 23 Oct | Data profiling and a small end-to-end technical trial. |
| 3 | 24 to 30 Oct | Draft data model, metric rules and system designs. |
| 4 | 31 Oct to 6 Nov | Reviewed design package submitted. |
| 5 | 7 to 13 Nov | Batch ingestion and clean core tables. |
| 6 | 14 to 20 Nov | Streaming path and integrated analytical tables. |
| 7 | 21 to 27 Nov | Reporting, integration tests and recovery evidence. |
| 8 | 28 Nov to 4 Dec | Implementation on 30 Nov; final package on 4 Dec. |

### Scope and planning assumptions

Both Olist datasets and their seller-level integration are core scope. The streaming input is controlled historical replay. Role ownership is defined by responsibility rather than an assumed team size; one member may hold more than one role. Resource access will be validated in Week 2. Optional alerts start only after the core system is stable.

## 3. Weekly work from planning to design

### Week 1 (15 to 16 October)

**Work:** Agree on the problem, business questions, core scope and exclusions. Prepare the proposal, schedule, role responsibilities, risk register and measurable success targets. Identify stakeholders and write user stories plus functional and non-functional requirements. Review the two source descriptions and compare the proposed batch and streaming approach with documented alternatives.

**Outputs:** Planning package, initial literature and source review, requirements document and GitHub document structure. Record questions for the lecturer. Lecturer feedback and grading criteria must be included only when actually provided.

**Completion check:** The team reviews the three initial packages and uploads the submission versions by 16 October.

**Owners:** Project coordination and documentation, with review from all technical roles.

### Week 2 (17 to 23 October)

**Work:** Download permitted source files, record versions and licenses, inspect schemas, missing values, key uniqueness and date coverage. Measure `mql_id` and `seller_id` match coverage. Test access to storage, Event Hubs, Databricks, Synapse and Power BI. Build a thin vertical slice using a few historical records from ingestion to a visible report.

**Outputs:** Profiling report, source inventory, initial data dictionary, access and cost checklist, and a working integration trial. Confirm the SQL serving representation and report refresh method before expanding the pipeline.

**Completion check:** A small sample can be ingested, transformed and queried; major permission and compatibility blockers have an assigned resolution.

**Owners:** Ingestion and cloud, processing and modeling, reporting and quality.

### Week 3 (24 to 30 October)

**Work:** Define fact table grains, dimension keys, seller attribution rules, valid order states and metric formulas. Draft the ERD, logical and physical schemas, architecture, DFDs and component interactions. Define replay event schema, historical cutoff, duplicate handling, watermark rules and late event policy. Prepare dashboard wireframes and test scenarios.

**Outputs:** Draft design pack, mapping specifications, metric dictionary, initial test plan and dashboard mockups.

**Completion check:** Walk one lead through a closed deal and seller sales, and one order through all pipeline layers without multiplying amounts.

**Owners:** Processing and modeling, with ingestion and reporting review.

### Week 4 (31 October to 6 November)

**Work:** Complete and review the use case, sequence, activity, state, class, component and deployment diagrams in the context of the pipeline. Finalize ERD, schemas, DFDs, UI guidance, integration and deployment strategy. Define job dependencies, configuration, security controls and validation criteria. Continue small prototypes only where they resolve design risk.

**Outputs:** System Analysis and Design submission, updated requirements and reviewed test plan.

**Completion check:** Design artifacts agree with the selected stack and both data sources; upload the reviewed package by 6 November.

**Owner:** Project coordination, with sign-off from each technical responsibility.

## 4. Weekly work from implementation to delivery

### Week 5 (7 to 13 November)

**Work:** Implement repeatable batch ingestion for commerce and marketing files, retain Bronze records and create Silver tables. Add schema checks, key checks, rejection reasons and run logs. Build customer, product, seller and date context. Add reproducible setup instructions and small automated checks.

**Outputs:** Working batch pipeline, clean core tables, quality reports, transformation code and initial README.

**Completion check:** A rerun produces no duplicate business rows; accepted and rejected records are traceable to the fixed input.

**Owners:** Ingestion and cloud, processing and modeling.

### Week 6 (14 to 20 November)

**Work:** Implement the replay producer, Event Hubs ingestion and checkpointed streaming processing. Use stable event IDs and prevent overlap between history and replay. Build order, item, payment and event facts. Integrate marketing leads and closed deals with seller sales, preserving unmatched records. Create Gold aggregates and the SQL serving views or snapshots.

**Outputs:** Integrated batch and streaming pipeline, seller acquisition marts, Gold tables and first KPI reconciliations.

**Completion check:** Replay duplicates and restart a job without changing the expected totals; report acquisition match coverage and use post-deal sales filters.

**Owners:** Ingestion and cloud, processing and modeling, with quality review.

### Week 7 (21 to 27 November)

**Work:** Build the four Power BI pages for sales, operations, seller acquisition and pipeline health. Validate filters and freshness labels. Run integration, malformed record, late event and restart tests. Measure latency and compare Gold totals with an independent reference calculation. Add operational alerts only if the core acceptance checks already pass.

**Outputs:** Dashboard, test results, defect log, recovery evidence, performance measurements and a feature-complete implementation candidate.

**Completion check:** All critical failures have a fix or an explicit scope decision; the complete demonstration runs on the selected environment.

**Owners:** Reporting and quality, supported by all implementation roles.

### Week 8 (28 November to 4 December)

**28 to 30 November:** Fix remaining implementation defects, verify a clean setup, finalize code organization and comments, review the README and execution guide, and create the implementation submission snapshot. Submit source code and execution evidence by 30 November.

**1 to 4 December:** Complete the test report, bug resolutions, user guide and technical documentation. Prepare slides, rehearse a reliable demonstration and record a backup video if practical. Keep final changes focused on fixes and documentation. Submit the final presentation, testing and reports by 4 December.

**Completion check:** The source repository, documentation, test evidence, dashboards and presentation describe the same final system.

**Owner:** Project coordination, with all roles responsible for their delivery evidence.
