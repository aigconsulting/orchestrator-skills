# Catalogo dei repo di skill AIG

Generato da `scripts/build_catalog.py` (non modificare a mano; vedi README, «Catalogo e deriva»). Lo SHA è quello di `main` del clone al momento della generazione.

| Repo | Ruolo | Skill | `main` | Orchestratori (passi) | Orchestratori (rinvio) |
| --- | --- | --- | --- | --- | --- |
| `GDPR-skills` | skills | 15 | `3a5043411036` | - | `cybersecurity-orchestrator`, `finance-orchestrator`, `funding-orchestrator` |
| `ai-act-skills` | skills | 16 | `d88573dc823c` | - | `cybersecurity-orchestrator`, `finance-orchestrator`, `funding-orchestrator` |
| `business-funding-skills` | skills | 20 | `ba366486305b` | `funding-orchestrator` | `finance-orchestrator` |
| `cybersecurity-skills` | skills | 6 | `dcf7ffbbce81` | `cybersecurity-orchestrator` | - |
| `design-italia-skills` | skills | 16 | `b9483038c6a1` | - | - |
| `digital-transformation-skills` | skills | 5 | `0ef355abe490` | - | - |
| `eu-funding-skills` | skills | 43 | `21993586f681` | `funding-orchestrator` | `finance-orchestrator` |
| `financial-analysis-skills` | skills | 5 | `16d2d2426398` | `finance-orchestrator` | - |
| `gap-analysis-skills` | skills | 1 | `38a14067374a` | - | `cybersecurity-orchestrator` |
| `innovation-skills` | skills | 5 | `d0cdd5697e11` | - | `funding-orchestrator` |
| `intellectual-property-skills` | skills | 5 | `0f03964c15d0` | - | `finance-orchestrator`, `funding-orchestrator` |
| `internationalization-skills` | skills | 5 | `c0dd7b6f2be2` | - | `finance-orchestrator`, `funding-orchestrator` |
| `investment-simulation-skills` | skills | 7 | `3b1ada041a53` | `finance-orchestrator` | - |
| `italian-institutional-editor-skills` | skills | 1 | `ed8b0b0b65a6` | - | - |
| `orchestrator-skills` | orchestrators | 3 | - | - | - |
| `remediation-planning-skills` | skills | 1 | `4213a806e6b1` | - | `cybersecurity-orchestrator` |
| `report-generation-skills` | skills | 1 | `d71a753ebc8a` | - | `cybersecurity-orchestrator` |
| `risk-management-skills` | skills | 5 | `b193de80389d` | `finance-orchestrator` | `cybersecurity-orchestrator`, `funding-orchestrator` |
| `skills-core` | core | 0 | `961ddb527f25` | - | - |
| `strategic-marketing-skills` | skills | 5 | `281ae7f9dfc0` | - | `finance-orchestrator`, `funding-orchestrator` |
| `training-skills` | skills | 8 | `46ee2c8254f1` | - | `funding-orchestrator` |
| `venture-capital-skills` | skills | 5 | `2b1421573bb7` | `finance-orchestrator` | - |

## Skill per repo

- `GDPR-skills` (15): `gdpr-breach`, `gdpr-cookies-marketing`, `gdpr-data-subject-rights`, `gdpr-dpia`, `gdpr-dpo`, `gdpr-garante-proceedings`, `gdpr-international-transfers`, `gdpr-italy`, `gdpr-lawful-basis`, `gdpr-notices`, `gdpr-orchestrator`, `gdpr-processors`, `gdpr-ropa`, `gdpr-scope-roles`, `gdpr-security`
- `ai-act-skills` (16): `ai-act-agid-pa`, `ai-act-conformity`, `ai-act-deadlines`, `ai-act-enforcement`, `ai-act-fria`, `ai-act-governance`, `ai-act-gpai`, `ai-act-high-risk-controls`, `ai-act-italy`, `ai-act-monitoring-incidents`, `ai-act-operator-roles`, `ai-act-orchestrator`, `ai-act-prohibited-practices`, `ai-act-risk-classifier`, `ai-act-scope`, `ai-act-transparency`
- `business-funding-skills` (20): `business-application-drafter`, `business-application-planner`, `business-application-reviewer`, `business-award-contract-manager`, `business-closure-obligations`, `business-execution-reporting`, `business-funding-classifier`, `business-funding-eligibility-checker`, `business-funding-financial-comparator`, `business-funding-opportunity-finder`, `business-grants`, `business-internationalization`, `business-investment-due-diligence`, `business-investment-readiness`, `business-post-submission-tracker`, `business-project-designer`, `business-soft-loans`, `business-startup-incubation`, `business-submission-checker`, `business-venture-capital`
- `cybersecurity-skills` (6): `architecture-assessment`, `compliance-assessment`, `cyber-risk-assessment`, `nis2-incident-notification`, `nis2-scope-classifier`, `nis2-security-measures`
- `design-italia-skills` (16): `italia-accessibility`, `italia-ai-assistant-designer`, `italia-app-designer`, `italia-content-design`, `italia-conversational-ui`, `italia-data-visualization`, `italia-design-orchestrator`, `italia-design-reviewer`, `italia-design-system`, `italia-document-designer`, `italia-infographic-designer`, `italia-presentation-designer`, `italia-responsive-design`, `italia-ui-components`, `italia-visual-communication`, `italia-web-designer`
- `digital-transformation-skills` (5): `digital-adoption-reviewer`, `digital-architecture-planner`, `digital-maturity-assessor`, `digital-process-designer`, `digital-roadmap-designer`
- `eu-funding-skills` (43): `eu-funding-application-planner`, `eu-funding-audit-readiness`, `eu-funding-business-model-designer`, `eu-funding-call-finder`, `eu-funding-closure-manager`, `eu-funding-cost-benefit-analysis`, `eu-funding-data-management`, `eu-funding-dissemination-planner`, `eu-funding-dnsh-checker`, `eu-funding-eligibility-checker`, `eu-funding-ethics-assessment`, `eu-funding-evaluator-simulator`, `eu-funding-financial-checker`, `eu-funding-gender-equality`, `eu-funding-grant-agreement-manager`, `eu-funding-hierarchy`, `eu-funding-impact-assessment`, `eu-funding-innovation-assessment`, `eu-funding-ipr-manager`, `eu-funding-logical-framework`, `eu-funding-monitoring-evaluation`, `eu-funding-needs-assessment`, `eu-funding-partnership-designer`, `eu-funding-policy-alignment`, `eu-funding-post-submission-tracker`, `eu-funding-procurement-checker`, `eu-funding-programme-finder`, `eu-funding-project-designer`, `eu-funding-project-intelligence`, `eu-funding-project-manager`, `eu-funding-proposal-drafter`, `eu-funding-proposal-reviewer`, `eu-funding-replication-scaling`, `eu-funding-reporting-manager`, `eu-funding-risk-manager`, `eu-funding-stakeholder-analysis`, `eu-funding-state-aid-checker`, `eu-funding-submission-checker`, `eu-funding-sustainability-planner`, `eu-funding-synergy-designer`, `eu-funding-theory-of-change`, `eu-funding-work-package-designer`, `eu-institutional-framework`
- `financial-analysis-skills` (5): `financial-business-plan-designer`, `financial-cash-management`, `financial-debt-sustainability`, `financial-performance-reviewer`, `financial-statement-analyzer`
- `gap-analysis-skills` (1): `gap-analysis`
- `innovation-skills` (5): `innovation-concept-designer`, `innovation-feasibility-planner`, `innovation-needs-assessor`, `innovation-technology-readiness`, `innovation-transfer-strategist`
- `intellectual-property-skills` (5): `ip-asset-inventory`, `ip-licensing-reviewer`, `ip-patent-landscape`, `ip-protection-strategist`, `ip-trademark-design-navigator`
- `internationalization-skills` (5): `export-compliance-navigator`, `export-plan-designer`, `export-readiness-assessor`, `international-market-analyzer`, `market-entry-strategist`
- `investment-simulation-skills` (7): `cash-flow-simulator`, `financing-scenario-comparator`, `investment-cost-analyzer`, `investment-decision-support`, `investment-return-analyzer`, `investment-scenario-designer`, `sensitivity-analyzer`
- `italian-institutional-editor-skills` (1): `italian-institutional-editor`
- `orchestrator-skills` (3): `cybersecurity-orchestrator`, `finance-orchestrator`, `funding-orchestrator`
- `remediation-planning-skills` (1): `remediation-planning`
- `report-generation-skills` (1): `report-generation`
- `risk-management-skills` (5): `risk-assessment`, `risk-context-designer`, `risk-identification`, `risk-monitoring-reviewer`, `risk-treatment-planner`
- `skills-core` (0): nessuna
- `strategic-marketing-skills` (5): `marketing-commercial-plan`, `marketing-competitive-analyzer`, `marketing-market-analyzer`, `marketing-positioning-strategist`, `marketing-segmentation-designer`
- `training-skills` (8): `adaptive-learning`, `ai-tutor`, `assessment-design`, `learning-analytics`, `learning-design`, `learning-evaluation`, `training-certification`, `training-orchestrator`
- `venture-capital-skills` (5): `vc-cap-table-simulator`, `vc-due-diligence-planner`, `vc-investment-readiness`, `vc-investor-scout`, `vc-pitch-designer`
