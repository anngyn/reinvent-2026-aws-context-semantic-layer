"""Draws static/images/1/architecture.png. Run from the repo root: python3 code/diagram.py"""
import math

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 860
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
f, fb, fs = ImageFont.truetype(FONT, 18), ImageFont.truetype(BOLD, 20), ImageFont.truetype(FONT, 16)
GREY, BLUE, GREEN, RED, ORANGE, BLACK = "#555555", "#1f5f99", "#2e7d32", "#c62828", "#e07b00", "#222222"


def box(x, y, w, h, title, lines, color, dashed=False):
    if dashed:
        for i in range(x, x + w, 16):
            d.line([(i, y), (min(i + 8, x + w), y)], fill=color, width=3)
            d.line([(i, y + h), (min(i + 8, x + w), y + h)], fill=color, width=3)
        for j in range(y, y + h, 16):
            d.line([(x, j), (x, min(j + 8, y + h))], fill=color, width=3)
            d.line([(x + w, j), (x + w, min(j + 8, y + h))], fill=color, width=3)
    else:
        d.rounded_rectangle([x, y, x + w, y + h], radius=12, outline=color, width=3)
    d.text((x + 14, y + 10), title, font=fb, fill=color)
    for i, line in enumerate(lines):
        d.text((x + 14, y + 40 + i * 23), line, font=f, fill="black")
    for t, fnt in [(title, fb)] + [(l, f) for l in lines]:
        if d.textlength(t, font=fnt) > w - 24:
            print("too wide:", t)


def arrow(points, color=GREY, label="", at=None):
    d.line(points, fill=color, width=3)
    (x1, y1), (x2, y2) = points[-2], points[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    for s in (+0.45, -0.45):
        d.line([(x2, y2), (x2 - 14 * math.cos(a + s), y2 - 14 * math.sin(a + s))], fill=color, width=3)
    if label:
        d.text(at, label, font=fs, fill=color)


d.text((30, 18), "What this workshop built in us-east-1, and what each consumer answered", font=fb, fill="black")

# Frames
for x, label in ((20, "Your data"), (420, "AWS Context: connections"), (820, "AWS Context: the graph"),
                 (1220, "Who asks")):
    d.rectangle([x, 56, x + 370, 660], outline="#999999", width=2)
    d.text((x + 12, 62), label, font=fs, fill=GREY)

# Your data
box(40, 100, 330, 120, "Amazon S3", ["wsctx-data-<acct>-us-east-1", "tables/loans/loans.csv (3 loans)",
                                     "policies/credit-risk-reporting-..."], BLUE)
box(40, 290, 330, 120, "AWS Glue Data Catalog", ["wsctx_lending.loans", "4 columns, each with a comment",
                                                 "catalog discovery: OPTED_IN"], BLUE)
box(40, 480, 330, 120, "Bedrock knowledge base", ["wsctx-policies (managed)", "S3 data source, prefix policies/",
                                                  "ingestion: 1 document, 137 s"], BLUE)
arrow([(205, 220), (205, 290)], BLUE)
arrow([(40, 160), (28, 160), (28, 540), (40, 540)], BLUE)

# Connections
box(440, 290, 330, 120, "Glue connection", ["wsctx-glue-lending", "Data ontology (managed ARN)",
                                            "no DataAccessRole: caller creds"], ORANGE)
box(440, 480, 330, 120, "Knowledge base connection", ["wsctx-policy-docs", "Business Process ontology",
                                                      "no DataAccessRole: caller creds"], ORANGE)
arrow([(370, 350), (440, 350)], ORANGE)
arrow([(370, 540), (440, 540)], ORANGE)

# Agent Context
box(840, 100, 330, 120, "MCP endpoint", ["context-mcp.us-east-1.api.aws/mcp", "SigV4, service context-mcp",
                                         "18 tools on 2 pages"], ORANGE)
box(840, 290, 330, 310, "Agent Context wsctx-lending", [
    "From Glue: table, columns,", "lineage (dataset, job)", "",
    "From the policy document:", "DOCUMENT node, METRIC", "\"default risk\" with a name only", "",
    "Expert edit: definition on the", "metric + 2 MAPS_TO edges"], ORANGE)
arrow([(770, 350), (840, 350)], ORANGE)
arrow([(770, 540), (840, 540)], ORANGE)
arrow([(1005, 290), (1005, 220)], ORANGE)

# Who asks
box(1240, 100, 330, 130, "Strands agent + MCP tools", ["Haiku 4.5, 5 read-only tools",
                                                       "before the edit: 27.3% (3 of 3)",
                                                       "after the edit: 2.75% (3 of 3)"], BLACK)
box(1240, 260, 330, 100, "AgenticRetrieve API", ["2.75% before and after the edit",
                                                 "cites the policy document"], BLACK)
box(1240, 390, 330, 100, "Credit risk expert", ["CreateChangeSet on the metric",
                                                "held for review once a policy is on"], GREEN)
box(1240, 520, 330, 100, "AWS Quick", ["not run: the account has", "no Quick subscription"], RED, dashed=True)
arrow([(1170, 160), (1240, 160)], BLACK)
arrow([(1170, 310), (1240, 310)], BLACK)
arrow([(1240, 440), (1170, 440)], GREEN)
arrow([(1240, 570), (1170, 570)], RED)

# Table-only agent, outside AWS Context
box(1240, 700, 330, 120, "Table-only agent", ["Haiku 4.5, describe_table + run_sql",
                                              "answer: 27.3% (3 of 3)"], BLACK)
box(40, 700, 330, 120, "Athena workgroup wsctx-wg", ["reads wsctx_lending.loans", "through the Glue catalog"], BLUE)
arrow([(1240, 760), (370, 760)], BLACK, "Glue schema and SQL through Athena, no AWS Context", (560, 734))

img.save("static/images/1/architecture.png")
print("wrote static/images/1/architecture.png")
