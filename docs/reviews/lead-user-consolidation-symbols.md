# Lead User Research symbol comparison

Compared canonical Python symbols with the merge base and each of the three source heads. Symbols unchanged on all four branches are omitted. A class row includes its methods and may change when one method changes.

`+` added relative to the merge base, `~` changed, `=` unchanged, `−` absent. The final column lists all source bodies that exactly match the consolidated AST, or the implementation that replaced an obsolete helper. Exact matches compare complete AST bodies. See the [capability and test matrix](lead-user-consolidation.md) for semantic and verification analysis.

## counterfactuals.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `StudyBasis` | + | + | − | #190, #191 |
| `StudyBasis.load` | + | + | − | #190, #191 |
| `StudyBasis.pass_criteria` | + | + | − | #190, #191 |
| `candidate_digest` | + | + | − | #190, #191 |
| `check_basis` | + | + | − | #190, #191 |
| `indexed` | + | + | − | #190, #191 |
| `inspect` | + | + | − | #190, #191 |
| `main` | + | + | − | #190, #191 |
| `read_json` | + | + | − | #190, #191 |
| `reject_non_finite` | + | + | − | #190, #191 |
| `scenario_digest` | + | + | − | #190, #191 |

## freeze_evidence.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `main` | ~ | ~ | = | #190, #191 |

## init_study.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `main` | ~ | ~ | ~ | New or reconciled |

## next_research_move.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `recommend` | ~ | ~ | ~ | #192 |
| `recommend_phase` | − | − | + | New or reconciled |
| `render_text` | = | = | ~ | #192 |

## provider_http.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `NoRedirect` | − | − | − | New or reconciled |
| `NoRedirect.redirect_request` | − | − | − | New or reconciled |
| `fetch_json` | − | − | − | New or reconciled |

## render_decision_brief.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `bullets` | ~ | ~ | = | #190, #191 |
| `evidence_links` | − | − | + | #192 |
| `main` | ~ | ~ | ~ | #190, #191 |
| `optional_analysis_lines` | + | + | − | #190, #191 |
| `redact_withheld_source_urls` | − | − | = | render_decision_brief.redact_withheld_sources |
| `redact_withheld_sources` | + | + | − | #190, #191 |
| `render` | + | + | − | New or reconciled |
| `render_action` | ~ | ~ | = | #190, #191 |
| `safe_join` | ~ | ~ | = | #190, #191 |
| `simulation_lines` | + | + | − | #190, #191 |
| `source_citation` | ~ | ~ | = | #190, #191 |

## report_safety.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `identifying_report_excerpt` | + | + | − | #190, #191 |
| `sensitive_text_variants` | ~ | ~ | = | #190, #191 |

## research_frontier.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `OutwardText` | − | − | + | #192 |
| `OutwardText.__init__` | − | − | + | #192 |
| `OutwardText.citation` | − | − | + | #192 |
| `OutwardText.clean` | − | − | + | #192 |
| `OutwardText.fields` | − | − | + | #192 |
| `Record` | − | − | + | #192 |
| `collect` | − | − | + | #192 |
| `explicit_generated` | − | − | + | #192 |
| `field_value` | − | − | + | #192 |
| `identity_aliases` | − | − | + | #192 |
| `main` | − | − | + | New or reconciled |
| `normalized_text` | − | − | + | #192 |
| `project` | − | − | + | New or reconciled |
| `read_state` | − | − | + | New or reconciled |
| `records` | − | − | + | #192 |
| `render_html` | − | − | − | New or reconciled |
| `render_markdown` | − | − | + | #192 |
| `string_values` | − | − | + | #192 |

## research_method.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `Method` | − | − | + | #192 |
| `checked_list` | − | − | + | #192 |
| `select_method` | − | − | + | #192 |

## research_refinements.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `claim_can_support_decision` | + | + | − | #190, #191 |
| `optional_object` | + | + | − | #190, #191 |
| `pivotal_claim_blockers` | + | + | − | #190, #191 |
| `validate_analog` | + | + | − | #190, #191 |
| `validate_claim_audit` | + | + | − | #190, #191 |
| `validate_conditional_mechanism` | + | + | − | #190, #191 |
| `validate_generation` | + | + | − | #190, #191 |
| `validate_hypothesis_contrast` | + | + | − | #190, #191 |
| `validate_interview_context` | + | + | − | #190, #191 |
| `validate_learning_iterations` | + | + | − | #190, #191 |
| `validate_next_observation` | + | + | − | #190, #191 |
| `validate_rare_search` | + | + | − | #190, #191 |
| `validate_test_design` | + | + | − | #190, #191 |
| `validate_transfer_contrasts` | + | + | − | #190, #191 |

## run_social_discovery.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `ImportedRecords` | − | − | + | #192 |
| `ImportedRecords.__init__` | − | − | + | #192 |
| `ImportedRecords.search` | − | − | + | #192 |
| `configure_x` | − | − | + | New or reconciled |
| `main` | − | − | + | New or reconciled |
| `read_json` | − | − | + | #192 |
| `read_plan` | − | − | + | #192 |
| `x_approval_plan` | − | − | − | New or reconciled |

## sample_discovery.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `inspection_batch` | + | + | − | #190, #191 |
| `main` | + | + | − | #190, #191 |

## screen_discovery.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `NoRedirect` | − | + | − | provider_http.NoRedirect |
| `NoRedirect.redirect_request` | − | + | − | provider_http.NoRedirect.redirect_request |
| `call_jev` | − | + | − | New or reconciled |
| `compare` | − | + | − | #191 |
| `digest` | − | + | − | #191 |
| `main` | − | + | − | #191 |
| `make_request` | − | + | − | #191 |
| `parse_response` | − | + | − | #191 |
| `plan` | − | + | − | #191 |
| `queue` | − | + | − | #191 |
| `screen` | − | + | − | #191 |
| `validate_input` | − | + | − | #191 |

## search_grok_x.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `NoRedirect` | − | + | − | provider_http.NoRedirect |
| `NoRedirect.redirect_request` | − | + | − | provider_http.NoRedirect.redirect_request |
| `date` | − | + | − | #191 |
| `digest` | − | + | − | #191 |
| `main` | − | + | − | #191 |
| `native_payload` | − | − | − | New or reconciled |
| `nonnegative_int` | − | + | − | #191 |
| `parse_response` | − | + | − | New or reconciled |
| `payload` | − | + | − | New or reconciled |
| `plan` | − | + | − | #191 |
| `post_id` | − | + | − | #191 |
| `run` | − | + | − | New or reconciled |
| `send_request` | − | + | − | New or reconciled |

## search_x.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `NoRedirect` | − | + | − | provider_http.NoRedirect |
| `NoRedirect.redirect_request` | − | + | − | provider_http.NoRedirect.redirect_request |
| `digest` | − | + | − | #191 |
| `fetch_page` | − | + | − | New or reconciled |
| `main` | − | + | − | #191 |
| `parse_page` | − | + | − | #191 |
| `plan` | − | + | − | #191 |
| `run` | − | + | − | #191 |
| `utc` | − | + | − | #191 |

## simulation_handoff.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `allowed_grade` | + | + | − | #190, #191 |
| `current_scenarios` | + | + | − | #190, #191 |
| `inspect` | + | + | − | #190, #191 |
| `load_requests` | + | + | − | #190, #191 |
| `load_review_receipts` | + | + | − | #190, #191 |
| `main` | + | + | − | #190, #191 |
| `nonempty` | + | + | − | #190, #191 |
| `packet_for` | + | + | − | #190, #191 |
| `prepared_packet` | + | + | − | #190, #191 |
| `private_material` | + | + | − | #190, #191 |
| `return_issue` | + | + | − | #190, #191 |
| `reviewed_provenance` | + | + | − | #190, #191 |
| `strings` | + | + | − | #190, #191 |

## social_providers.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `GitHub` | − | − | + | #192 |
| `GitHub.hit` | − | − | + | #192 |
| `GitHub.search` | − | − | + | #192 |
| `HackerNews` | − | − | + | #192 |
| `HackerNews.search` | − | − | + | #192 |
| `Jev` | − | − | + | New or reconciled |
| `Jev.__call__` | − | − | + | New or reconciled |
| `Jev.__init__` | − | − | + | New or reconciled |
| `Jev.accepts` | − | − | − | New or reconciled |
| `Jev.payload` | − | − | − | New or reconciled |
| `NoRedirect` | − | − | + | Removed — inspect |
| `NoRedirect.redirect_request` | − | − | + | provider_http.NoRedirect.redirect_request |
| `PublicProvider` | − | − | + | #192 |
| `PublicProvider.accepts` | − | − | + | #192 |
| `Reddit` | − | − | + | #192 |
| `Reddit.children` | − | − | + | #192 |
| `Reddit.comments` | − | − | + | #192 |
| `Reddit.hit` | − | − | + | #192 |
| `Reddit.public_posts` | − | − | + | #192 |
| `Reddit.search` | − | − | + | #192 |
| `XSearch` | − | − | + | New or reconciled |
| `XSearch.__init__` | − | − | + | New or reconciled |
| `XSearch.hit` | − | − | + | #192 |
| `XSearch.lookup` | − | − | + | #192 |
| `XSearch.resume_usage` | − | − | + | #192 |
| `XSearch.search` | − | − | + | New or reconciled |
| `YouTube` | − | − | + | #192 |
| `YouTube.comment` | − | − | + | #192 |
| `YouTube.search` | − | − | + | #192 |
| `YouTube.video` | − | − | + | #192 |
| `bounded` | − | − | + | #192 |
| `credential` | − | − | + | #192 |
| `request_json` | − | − | + | New or reconciled |
| `source_dicts` | − | − | + | #192 |
| `thread_target` | − | − | + | #192 |
| `timestamp` | − | − | + | #192 |
| `x_urls` | − | − | + | search_grok_x.parse_response |

## social_research.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `ProviderFailure` | − | − | + | #192 |
| `ProviderFailure.__init__` | − | − | + | #192 |
| `ProviderUnavailable` | − | − | + | #192 |
| `ProviderUnavailable.__init__` | − | − | + | #192 |
| `QueryRoute` | − | − | + | #192 |
| `SearchHit` | − | − | + | #192 |
| `SearchProvider` | − | − | + | #192 |
| `SearchProvider.search` | − | − | + | #192 |
| `_bounded` | − | − | + | #192 |
| `_checkpoint_lock` | − | − | + | #192 |
| `_classifier_result` | − | − | + | New or reconciled |
| `_contains_secret` | − | − | + | #192 |
| `_date` | − | − | + | #192 |
| `_identity` | − | − | + | #192 |
| `_lead_id` | − | − | + | #192 |
| `_new_state` | − | − | + | #192 |
| `_next_route` | − | − | + | #192 |
| `_register_hit` | − | − | + | #192 |
| `_result_charge` | − | − | + | #192 |
| `_route_record` | − | − | + | #192 |
| `_run_plan` | − | − | + | New or reconciled |
| `_safe_token` | − | − | + | #192 |
| `_save_size` | − | − | + | #192 |
| `_screen_snippet` | − | − | + | #192 |
| `_scrub` | − | − | + | #192 |
| `_usage` | − | − | + | #192 |
| `_validate_state` | − | − | + | #192 |
| `build_query_routes` | − | − | + | #192 |
| `load_checkpoint` | − | − | + | #192 |
| `normalize_primary_url` | − | − | + | #192 |
| `run_discovery` | − | − | + | #192 |
| `sanitize_text` | − | − | + | #192 |
| `save_checkpoint` | − | − | + | #192 |

## study_fingerprint.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `_normalized_state` | ~ | ~ | = | #190, #191 |
| `canonical_digest` | + | + | − | #190, #191 |
| `evidence_fingerprint` | ~ | ~ | = | #190, #191 |
| `shaping_basis_digest` | + | + | − | #190, #191 |
| `study_fingerprint` | ~ | ~ | = | #190, #191 |

## validate_study.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `main` | ~ | ~ | ~ | New or reconciled |

## validation_state.py

| Symbol | #190 | #191 | #192 | Consolidated body |
| --- | --- | --- | --- | --- |
| `validate_manifest_state` | ~ | ~ | = | #190, #191 |
