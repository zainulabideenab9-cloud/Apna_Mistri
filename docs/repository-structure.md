# Apna Mistri repository structure

```text
apna-mistri/
├── README.md
├── .gitignore
├── docs/
│   ├── implementation-plan.md
│   ├── repository-structure.md
│   ├── architecture.md
│   ├── protocol.md
│   ├── database-schema.md
│   ├── requirements.md
│   ├── acceptance-matrix.md
│   ├── data-dictionary.md
│   ├── pricing-methodology.md
│   ├── trust-score-methodology.md
│   ├── testing-plan.md
│   └── stitch/
│       ├── design-link.md
│       ├── customer-prompt.md
│       ├── worker-prompt.md
│       └── ui-review-checklist.md
├── android_app/
│   ├── pubspec.yaml
│   ├── lib/
│   │   ├── main_customer.dart
│   │   ├── main_worker.dart
│   │   ├── app/
│   │   ├── core/
│   │   ├── data/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── customer/
│   │   │   └── worker/
│   │   └── shared/
│   ├── assets/
│   │   └── translations/
│   ├── test/
│   ├── integration_test/
│   └── android/
├── admin_dashboard/
│   ├── README.md
│   ├── package.json
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   └── styles/
│   └── tests/
├── server/
│   ├── requirements.txt
│   ├── app/
│   │   ├── server.py
│   │   ├── connection_handler.py
│   │   ├── config.py
│   │   ├── protocol/
│   │   ├── handlers/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── matching/
│   │   ├── pricing/
│   │   ├── trust/
│   │   ├── database/
│   │   ├── security/
│   │   └── logging/
│   ├── data/
│   │   ├── seed/
│   │   │   ├── lahore_areas.csv
│   │   │   ├── job_categories.csv
│   │   │   └── survey_rates.csv
│   │   └── models/
│   │       └── price_model.pkl
│   ├── scripts/
│   └── tests/
└── tools/
    ├── google_sheets/
    │   ├── lahore_areas_template.csv
    │   └── survey_rates_template.csv
    └── test_clients/
```
