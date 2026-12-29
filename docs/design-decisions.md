[🇬🇧 English](design-decisions.md) | [🇯🇵 日本語](design-decisions.ja.md)

# Design Decisions

Why the work is automated around the existing Excel templates, and what that rules out. For the reason behind each technology, see [Tech Stack in the README](../README.md#tech-stack).

## Keep the templates

Redesigning the templates to suit a system would make people relearn how to read and fill them in. When a new tool goes unused, the cause is more often this effort than a missing feature.

So the Excel templates are left untouched, and only "which field goes in which cell" is kept apart, in a YAML mapping. The form's inputs and the table's columns are both built from that mapping. Adding a template takes one Excel file and one mapping, with no change to the screens' code.

## Keep two ways in

With only a form, people who are less comfortable with computers would have to learn a new screen. With only a shared folder, the retyping would remain. So both stay, and people choose.

| | Form (Route A) | Shared folder (Route B) |
|---|---|---|
| What people do | Enter fields on the web | Write and save in Excel as before |
| Source of the data | The record in SQLite | The saved Excel file |
| Correcting a document | Create it again with the form | Edit the Excel file and save it again |
| Listing | A table with a column per field, and the PDF list | The PDF list only, with a "shared folder" badge |
| Search | Yes | No |

Documents in the shared folder are not searchable because no fields are recorded for them.

Excel writes to a file several times during one save. To avoid converting each time, the PDF is made after one second without further writes.

## Show only PDFs on the web

The web screens have no Excel download button. A document made with the form comes from the record in SQLite, so if someone downloaded the Excel file and edited it, the record and the document would disagree. Excel files in the shared folder can be opened directly and need no download.

Showing Excel in a browser without breaking the layout takes heavy software. A PDF can be viewed and printed with the browser alone.

## Stop at keyword search

The problem is the effort of finding past documents. Searching by name or room number is enough, so it uses the full-text search built into SQLite (FTS5). There is no AI search in natural language, because it would require an API key and make the project harder to try.

## Two roles and no admin screen

There are only two roles: `viewer`, who can only look, and `editor`, who can also create documents with the form. Registering users once at installation is enough, so there is no screen for adding them. They go directly into the database.

## Keep industry details in one place

Once it was built, the only parts specific to property management were the templates, the mappings and the sample data. Filling, watching, converting and searching are the same in any industry. The code is split accordingly.

| Location | Contents | Relation to the rest |
|---|---|---|
| `packages/` | Filling templates (`template_fill`) and watching a folder (`watch_convert`) | Does not use `app/`; each also works as a CLI on its own |
| `app/` | API and screens | Combines `packages/` |
| `examples/mansion/` | Fictional templates, mappings and sample data | The location to load from is a setting |

Real templates and data from clients are never put in this repository.

## Distribute it as something to clone

Users replace the templates with their own, so having the code at hand to edit suits them better than installing a package. Publishing on PyPI would also bring the ongoing work of versioning and backward compatibility.

There is no hosted demo either, because visitors could not try saving to a shared folder from a browser. Instead, `docker compose up` alone starts it with sample data.

## What this setup cannot do

- **Search by part of a name**: search matches whole words separated by spaces or symbols. A document entered as "山田 太郎" is found by "山田", but one entered as "山田太郎" is not
- **Convert existing files in bulk**: Excel files that were already in the shared folder get no PDF until they are saved again
- **Remove PDFs from the shared folder automatically**: deleting or renaming an Excel file leaves the old PDF behind
- **Edit records**: there is no screen for correcting or deleting a document made with the form
