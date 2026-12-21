# PyPOS — Point of Sale System

A desktop point-of-sale and shop-management program for a small electronics store, written in Python with Tkinter. It runs fully offline, stores its data in plain CSV files, and needs no third-party packages.

This was built as a team project for **CET111 – Introduction to Computer and Programming, Phase 2**. It is a seven-member student project: the modules are split between the team, and each source file names the member who owns it.

## What it does

- **Sales screen** — build a basket, scan or type barcodes, apply discounts, take payment and print an invoice.
- **Invoices and held invoices** — issue, review, return, and park a sale to finish later.
- **Products** — categories, cost and sale price, stock levels with a low-stock warning, multiple barcodes per product.
- **Customers and suppliers** — contact details and credit limits.
- **Bookings** — reserve a product for a customer with a deposit.
- **Purchases** — record stock coming in from a supplier.
- **Expenses, shift and reports** — daily takings, profit, best sellers and a full activity log.
- **Users and permissions** — owner, manager and cashier roles, with every action written to a log.
- **Backups** — one-click copy of the whole data folder.

The interface is in Arabic and reads right to left. All colours live in `ui.py`, so the whole look can be changed in one place.

## Requirements

Python 3.8 or newer with Tkinter, which ships with the standard Windows and macOS installers. No internet connection and no extra libraries are needed.

## How to run

```bash
python make_demo_data.py   # first run only: fills the data folder with demo products and users
python main.py             # starts the program
```

Demo logins (all with password `1234`):

| Username | Role |
| --- | --- |
| `owner` | full access |
| `manager` | everything except user management |
| `cashier` | sales, invoices and customers |

Tests for the data layer:

```bash
python test_pypos.py
```

## Project layout

| File | Purpose |
| --- | --- |
| `main.py` | entry point, login, sidebar navigation |
| `ui.py` | shared colours, fonts and widgets |
| `storage.py` | loads and saves the CSV tables in `data/` |
| `validation.py` | input checks (prices, quantities, phone numbers) |
| `sales.py` | sales screen and cart |
| `invoices.py` | invoices, returns and held invoices |
| `products.py`, `product_edit.py` | product list and editor |
| `customers.py`, `bookings.py` | customers and reservations |
| `purchases.py`, `money.py` | supplier purchases, expenses, shift |
| `reports.py` | dashboard and reports |
| `users.py` | users, roles and the activity log |
| `files_extra.py` | backup helper |
| `make_demo_data.py` | generates the demo data set |
| `test_pypos.py` | tests for the storage layer |

Data lives in `data/` as one CSV file per table.

## About this repository

PyPOS is a team project: seven students built it together for CET111, splitting the program into the modules above, one or two files each. This repository is one member's copy of the finished code.

My own part was the shared interface layer in `ui.py` and the input checks in `validation.py`.
