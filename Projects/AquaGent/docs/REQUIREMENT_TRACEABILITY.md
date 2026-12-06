# Requirement traceability — latest Lab 5

Basis: Lab 5 pp. 4–50 (UC definitions and planned test criteria). All 40 IDs and their UC links are retained. The descriptions are short extracts of the Flow rows. Test names refer to `tests/test_api.py` (prefix `test_` omitted). Coverage means the mapped behavior was implemented and exercised to some extent, **not** a formal 40/40 acceptance certification.

| Requirement | Use cases | Implementation focus | Related automated evidence | Scope note |
|---|---|---|---|---|
| REQ-01 | UC-01 | Submit credentials. Identity API: validate active user and password hash in users. | login_roles / invalid_login | Local academic demo; further acceptance testing required. |
| REQ-02 | UC-01, UC-09 | Request protected action. Identity API: read current users, roles and security_settings. | forbidden / login_roles / admin | Local academic demo; further acceptance testing required. |
| REQ-03 | UC-02, UC-06, UC-08 | Open/refresh plant status. Monitoring API: read devices and latest telemetry. | monitor_reports_quality / missing_history_and_relational_integrity | Latest simulated status; no live device. |
| REQ-04 | UC-02, UC-06 | Open/refresh weather view. Monitoring API: read latest weather_readings from Weather | monitor_reports_quality / source_inputs_and_validation | Simulated observations only. |
| REQ-05 | UC-02, UC-08 | Open/refresh sensors. Monitoring API: read registered devices and telemetry from Plant | monitor_reports_quality / missing_history_and_relational_integrity | Simulated telemetry only. |
| REQ-06 | UC-02 | Open/refresh tank view. Monitoring API: read valid tank telemetry from Plant Sensors / | monitor_reports_quality / safety_alerts | Simulated tank values. |
| REQ-07 | UC-03, UC-06 | Open forecast for selected window. Planning API: read forecasts for both methods. | plans_and_decisions / source_inputs_and_validation | Model estimates, not field-validated. |
| REQ-08 | UC-03, UC-06 | Open energy forecast. Planning API: read same-window forecasts. | plans_and_decisions | Illustrative energy rates. |
| REQ-09 | UC-03, UC-06 | Request comparison. Planning API: match forecasts to same planning_inputs snapshot. | plans_and_decisions | Common input ID; same window. |
| REQ-10 | UC-03 | Submit planning window and inputs (weather and plant-source records). Planning API: | plans_and_decisions / safety_alerts | Worker evaluated on source inputs. |
| REQ-11 | UC-03 | Open selected plan ID. Planning API: read operating_plans by exact ID. | plans_and_decisions | Local academic demo; further acceptance testing required. |
| REQ-12 | UC-03, UC-04 | Open selected plan safety view. Planning API: read safety_checks for exact plan. | plans_and_decisions / safety_alerts | Checks persisted; UI supports exact plan selection. |
| REQ-13 | UC-03 | Attempt approval of selected plan. Planning API: recheck current safety; FAIL/UNKNOWN | safety_alerts | Server denies failed/unknown current conditions. |
| REQ-14 | UC-03 | Submit approval of plan. Planning API: verify current role and all checks PASS; confirm | plans_and_decisions | Only operator can decide pending plan. |
| REQ-15 | UC-03 | Continue authorized safe approval. Planning API: atomically persist Approved and | plans_and_decisions | Durable local DB; physical dispatch excluded. |
| REQ-16 | UC-03 | Submit rejection for pending plan. Planning API: persist Rejected in | plans_and_decisions | Local academic demo; further acceptance testing required. |
| REQ-17 | UC-03 | Evaluate rejected plan for dispatch. Planning API: check saved decision before Device | plans_and_decisions | No commands are dispatched in demo; real command path not exercised. |
| REQ-18 | UC-04, UC-08 | Plant device telemetry triggers rule. Alert API: evaluate telemetry and persist unique alarms | safety_alerts | Scenario-driven threshold events; no continuous hardware feed. |
| REQ-19 | UC-04, UC-08 | Internal freshness check finds required reading absent. Alert API: check devices/telemetry | safety_alerts / missing_history_and_relational_integrity | Missing-reading scenario tested; autonomous freshness scheduler not implemented. |
| REQ-20 | UC-04, UC-08 | Internal timeout detects registered equipment nonresponse. Alert API: check device | safety_alerts | Offline scenario tested; physical ACK/timeout integration not implemented. |
| REQ-21 | UC-05, UC-10 | Select local day and open/refresh. Reporting API: read valid water_production records. | monitor_reports_quality | Seeded simulated daily totals. |
| REQ-22 | UC-05, UC-10 | Open/refresh target for same day. Reporting API: read approved demand_targets. | monitor_reports_quality | Seeded approved targets. |
| REQ-23 | UC-05, UC-06, UC-10 | Request daily compliance. Reporting API: compare compatible production and target for | monitor_reports_quality / missing_history_and_relational_integrity | Local academic demo; further acceptance testing required. |
| REQ-24 | UC-06 | Select start and end dates. Reporting API: filter telemetry and weather_readings to interval. | missing_history_and_relational_integrity | Archived simulated records; interval filtering implemented; not long-history load-tested. |
| REQ-25 | UC-06 | Open/refresh interval energy view. Reporting API: read energy_readings for interval. | monitor_reports_quality | Seeded simulated energy records. |
| REQ-26 | UC-07 | Open/refresh water-quality view. Quality API: read water_quality_samples. | monitor_reports_quality | Recorded demo pH/TDS; no potable claim. |
| REQ-27 | UC-06, UC-08 | Open/refresh health view. Monitoring API: read devices and last valid telemetry. | monitor_reports_quality | Status from simulated telemetry; no real health calibration. |
| REQ-28 | UC-06, UC-10 | Request report for interval. Reporting API: compute available indicators from recorded | monitor_reports_quality / missing_history_and_relational_integrity | Available KPIs shown; LCOW unavailable without cost inputs. |
| REQ-29 | UC-08 | Technician requests matching logs. Maintenance API: enforce technician role; filter | maintenance / forbidden | Device-filtered logs; no production diagnostics integration. |
| REQ-30 | UC-08 | Submit sensor verification after maintenance. Maintenance API: record result, sensor device | maintenance | Exact device/type; optional general verification differs from mandatory alarm link in ER design. |
| REQ-31 | UC-08 | Submit equipment verification after maintenance. Maintenance API: record result, | maintenance | Exact device/type; optional general verification. |
| REQ-32 | UC-08 | Confirm alarm resolution. Maintenance API: check successful required verification, then | maintenance | Matching alarm and successful latest verification. |
| REQ-33 | UC-01 | Admin submits valid account. Identity API: insert active users record. | admin | Demo account creation. |
| REQ-34 | UC-01 | Admin selects account to disable. Identity API: set users.active false. | admin | Existing session denied on next request. |
| REQ-35 | UC-09 | Submit allowed role for target user. Identity API: update users.role_id. | admin | Current role enforced server-side. |
| REQ-36 | UC-01 | Admin adds or edits sensor/device. Registry API: validate and update devices. | admin | Registry add/update; no hardware provisioning. |
| REQ-37 | UC-09 | Request activity logs for interval. Identity API: filter audit_logs by occurred_at. | admin | Audit period filter; not immutable compliance-grade logging. |
| REQ-38 | UC-09 | Submit valid access/security setting. Identity API: update security_settings and apply policy | policy_next_request | Session lifetime setting tested; broader security settings/MFA not implemented. |
| REQ-39 | UC-10 | Open/refresh service alerts. Reporting API: filter alarms with service_impact. | safety_alerts | Service-impact flags in simulated alarms. |
| REQ-40 | UC-06, UC-08 | Select period and open/refresh history. Reporting API: filter equipment alarms by | maintenance | Equipment alarm interval filter exists; limited dataset, not exhaustive boundary testing. |
