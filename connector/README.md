# Connector for AI apps

This is a small MCP server. With it an AI app like Claude Desktop can read your bank files, sort them with you and answer questions about your budget. It uses the same code as the website, so the numbers are the same.

## Install it in Claude Desktop

1. Download [spending-analyzer.mcpb](https://phonixdrive.github.io/spending-analyzer/spending-analyzer.mcpb).
2. Open the file. Claude Desktop shows what it can do and asks if you want to install it.
3. Pick the folder where your data should be saved. You can also type names of people that should be hidden.
4. Say something like "Add my bank file from Downloads/november.csv, it is my checking account."

To try it without a file, say "Open the example student in Spending Analyzer."

## Use it in another app that supports MCP

You need Node 18 or newer. Download the repository and add this to the settings of the app.

```json
{ "mcpServers": { "spending-analyzer": { "command": "node", "args": ["/full/path/to/spending-analyzer/connector/server/index.js"] } } }
```

## What it can do

| Tool | What it does |
|---|---|
| `add_bank_file` | Reads a CSV or a PDF statement |
| `stores_to_sort`, `save_sorting` | Gives the new charges to the AI app with our prompt, and checks its answers with our code |
| `questions`, `save_answers` | Asks you about the charges that only you can know, and saves what you say |
| `overview`, `months`, `bills`, `find_charges` | The numbers of the plan |
| `can_i_afford` | What a purchase changes |
| `change_settings` | Balance, goal, budget and bills |
| `open_example`, `close_example` | The example students from the website |

## What you should know

- Your data is one file in the folder that you picked. You can open the same file on the website with "Open a saved file".
- The connector itself sends nothing over the internet. The AI app reads the charges and numbers that it asks for, so the company behind that app gets them.
- Charges have short codes, so the AI app does not get the raw bank text. Long numbers are taken out of the prompt for sorting, but names of people can still be in it. In our test 13 of 23 names were still there, so use the setting for hidden names.
- We tested the connector with an MCP client and with the example students. It is not part of the results in our paper.
- It cannot log in to a bank, move money or cancel anything.
