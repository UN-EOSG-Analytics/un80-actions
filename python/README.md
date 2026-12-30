# Data Processing

- Exported from Excel via Power Automate (un80-actions)
- pushed to GitHub via HTTP REST API
  - used classic Personal Access Token (PAT) with repo scope of the [@EOSG-SPMU](https://github.com/EOSG-SPMU) account
  - https://github.com/settings/tokens
- daily refresh
- if `action_entities` arrives completely empty, the last published values are kept (changes to entities only appear once the column is filled again)