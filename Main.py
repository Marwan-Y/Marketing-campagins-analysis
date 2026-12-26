import csv
import os
import sys
import webbrowser
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import tkinter as tk
from tkinter import filedialog
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

os.chdir(os.path.dirname(os.path.abspath(__file__)))

if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))  # running as .exe
else:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
console = Console()

# The columns we need, with other names a file might use
COLUMNS = {
    "Campaign_Name": ["campaign name", "campaign"],
    "Channel": ["channel", "platform"],
    "Objective": ["objective", "goal"],
    "Region": ["region", "market"],
    "Status": ["status"],
    "Spend_USD": ["spend usd", "spend", "cost"],
    "Revenue_USD": ["revenue usd", "revenue", "sales"],
    "Impressions": ["impressions", "views"],
    "Clicks": ["clicks"],
    "Leads": ["leads"],
    "Conversions": ["conversions", "orders"],
}
REQUIRED = ["Campaign_Name", "Spend_USD", "Revenue_USD"]  # the rest is optional
NUMBERS = ["Spend_USD", "Revenue_USD", "Impressions", "Clicks", "Leads", "Conversions"]


# Read the file, even when every row is squeezed into one column
def read_file(path):
    if path.lower().endswith(".csv"):
        data = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    else:
        data = pd.read_excel(path)

    if len(data.columns) == 1 and "," in str(data.columns[0]):
        lines = [str(data.columns[0])] + data.iloc[:, 0].dropna().astype(str).tolist()
        rows = list(csv.reader(lines))
        data = pd.DataFrame(rows[1:], columns=rows[0])
    return data


def load_data():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    path = filedialog.askopenfilename(parent=root, filetypes=[("Excel and CSV", "*.xlsx *.csv")])
    root.destroy()
    if not path:
        return None

    try:
        data = read_file(path)
    except Exception as error:
        console.print(f"[red]Could not open the file: {error}[/red]")
        return None

    # Rename the file's columns to our names, ignoring capitals and underscores
    names = {alias: column for column, aliases in COLUMNS.items() for alias in aliases}
    data = data.rename(columns=lambda c: names.get(" ".join(str(c).replace("_", " ").lower().split()), c))

    if "Status" not in data:
        data["Status"] = "Unknown"

    missing = [c for c in REQUIRED if c not in data]
    if missing:
        console.print(f"[red]Missing columns: {', '.join(missing)}[/red]")
        return None

    # Turn text such as "$1,200" into numbers, then drop unusable rows
    for column in [c for c in NUMBERS if c in data]:
        text = data[column].astype(str).str.replace(r"[$,]", "", regex=True)
        data[column] = pd.to_numeric(text, errors="coerce")
    before = len(data)
    data = data.dropna(subset=["Spend_USD", "Revenue_USD"])
    data = data[data["Spend_USD"] > 0]
    if data.empty:
        console.print("[red]No usable rows in this file.[/red]")
        return None

    console.print(f"[green]Loaded {len(data)} campaigns, skipped {before - len(data)} rows.[/green]")
    return data


# Green = strong, yellow = fair, red = weak
def color_for(roas):
    if roas >= 3:
        return "green"
    if roas >= 1.8:
        return "yellow"
    return "red"


# Spend, revenue and ROAS for each group
def totals_by(column):
    totals = df.groupby(column)[["Spend_USD", "Revenue_USD"]].sum()
    totals["ROAS"] = totals["Revenue_USD"] / totals["Spend_USD"]
    return totals.sort_values("ROAS", ascending=False)


# The headline numbers, shown as cards
def show_cards():
    spend = df["Spend_USD"].sum()
    revenue = df["Revenue_USD"].sum()
    cards = [
        ("Spend", f"${spend:,.0f}", "cyan"),
        ("Revenue", f"${revenue:,.0f}", "green"),
        ("ROAS", f"{revenue / spend:.2f}", "yellow"),
        ("Campaigns", str(len(df)), "magenta"),
    ]
    console.print(Columns([Panel(f"[bold]{value}[/bold]", title=name, border_style=color, padding=(1, 3))
                           for name, value, color in cards]))


def scoreboard(column):
    if column not in df:
        console.print(f"[yellow]This file has no {column} column.[/yellow]")
        return
    totals = totals_by(column)
    best = totals["ROAS"].max()
    table = Table(title=f"ROAS by {column}", header_style="bold cyan")
    for header in [column, "Spend", "Revenue", "ROAS", "Score"]:
        table.add_column(header)
    for name, row in totals.iterrows():
        color = color_for(row["ROAS"])
        bar = "█" * max(1, round(row["ROAS"] / best * 25))
        table.add_row(name, f"${row['Spend_USD']:,.0f}", f"${row['Revenue_USD']:,.0f}",
                      f"[{color}]{row['ROAS']:.2f}[/{color}]", f"[{color}]{bar}[/{color}]")
    console.print(table)


# How many people make it through each step
def funnel():
    steps = [c for c in ["Impressions", "Clicks", "Leads", "Conversions"] if c in df]
    if not steps:
        console.print("[yellow]This file has no funnel columns.[/yellow]")
        return
    colors = ["blue", "cyan", "yellow", "green"]
    widths = [50, 36, 24, 14]  # drawing only, not to scale
    previous = None
    for step, color, width in zip(steps, colors, widths):
        total = df[step].sum()
        note = "" if previous is None else f"  ({total / previous:.1%} of the step above)"
        console.print(("█" * width).center(50), style=color)
        console.print(f"{step}: {total:,.0f}{note}".center(50), style="bold", highlight=False)
        previous = total


def losing_campaigns():
    losers = df[df["Revenue_USD"] < df["Spend_USD"]].copy()
    losers["Loss"] = losers["Spend_USD"] - losers["Revenue_USD"]
    table = Table(title="Losing campaigns (biggest loss first)", header_style="bold red")
    for header in ["Campaign", "Status", "Loss"]:
        table.add_column(header)
    for _, row in losers.sort_values("Loss", ascending=False).iterrows():
        table.add_row(row["Campaign_Name"], str(row["Status"]), f"[red]${row['Loss']:,.0f}[/red]")
    console.print(table)


# Four charts in one picture, opened on screen
def dashboard():
    # Use Channel if the file has it, otherwise compare campaigns
    column = "Channel" if "Channel" in df else "Campaign_Name"
    groups = totals_by(column).head(10)

    fig, axes = plt.subplots(2, 2, figsize=(16, 11))
    fig.suptitle("Marketing Campaign Dashboard", fontsize=18, fontweight="bold")

    axes[0, 0].barh(groups.index, groups["ROAS"], color=[color_for(r) for r in groups["ROAS"]])
    axes[0, 0].set_title(f"ROAS by {column} (top 10)")
    axes[0, 0].invert_yaxis()

    axes[0, 1].pie(groups["Spend_USD"], labels=groups.index, autopct="%1.0f%%", wedgeprops={"width": 0.4})
    axes[0, 1].set_title("Where the money goes")

    if "Objective" in df:
        goals = totals_by("Objective")
        bars = axes[1, 0].bar(goals.index, goals["ROAS"], color="steelblue")
        axes[1, 0].bar_label(bars, labels=[f"${value:.2f}" for value in goals["ROAS"]])
        axes[1, 0].set_title("Revenue earned per $1 spent, by objective")
    else:
        profit = (df["Revenue_USD"] - df["Spend_USD"]).groupby(df["Campaign_Name"]).sum()
        profit = profit.sort_values(ascending=False).head(10)
        bars = axes[1, 0].bar(profit.index, profit, color="steelblue")
        axes[1, 0].bar_label(bars, labels=[f"${value:,.0f}" for value in profit])
        axes[1, 0].set_title("Revenue minus spend, by campaign (top 10)")
        axes[1, 0].tick_params(axis="x", rotation=30)
    axes[1, 0].margins(y=0.15)

    loss = df["Spend_USD"] - df["Revenue_USD"]
    losers = df[loss > 0]
    loss = loss[loss > 0].sort_values()  # biggest ends up at the top
    positions = range(len(loss))
    axes[1, 1].barh(positions, loss, color="red")
    axes[1, 1].set_yticks(positions, losers.loc[loss.index, "Campaign_Name"], fontsize=7)
    axes[1, 1].set_title("Losing campaigns")
    axes[1, 1].set_xlabel("Money lost ($)")

    fig.tight_layout()
    fig.savefig("dashboard.png", dpi=130)
    plt.close(fig)
    webbrowser.open(Path("dashboard.png").resolve().as_uri())
    console.print("[green]Saved dashboard.png[/green]")


menu = """[bold]1.[/bold] Channels
[bold]2.[/bold] Objectives
[bold]3.[/bold] Regions
[bold]4.[/bold] Sales funnel
[bold]5.[/bold] Losing campaigns
[bold]6.[/bold] Open chart dashboard
[bold]7.[/bold] Load another file
[bold]0.[/bold] Exit"""

actions = {
    "1": lambda: scoreboard("Channel"),
    "2": lambda: scoreboard("Objective"),
    "3": lambda: scoreboard("Region"),
    "4": funnel,
    "5": losing_campaigns,
    "6": dashboard,
}

df = load_data()
if df is None:
    raise SystemExit("No file loaded.")
show_cards()
while True:
    console.print(Panel(menu, title="[bold yellow]Marketing Analysis[/bold yellow]",
                        border_style="magenta", expand=False))
    choice = input("Enter choice: ").strip()
    if choice == "0":
        break
    elif choice == "7":
        new_data = load_data()
        if new_data is not None:
            df = new_data
            show_cards()
    elif choice in actions:
        actions[choice]()
    else:
        console.print("[bold red]Invalid choice.[/bold red]")