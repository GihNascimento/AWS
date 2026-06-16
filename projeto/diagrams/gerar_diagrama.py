"""
Gera o diagrama da arquitetura do sistema de matrícula distribuída.
Execute: python diagrams/gerar_diagrama.py
Requer: pip install matplotlib
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch


def draw_box(ax, x, y, w, h, label, color, text_color="white", fontsize=11):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2), w, h,
        boxstyle="round,pad=0.05",
        linewidth=1.5,
        edgecolor="#333333",
        facecolor=color,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(x, y, label, ha="center", va="center",
            fontsize=fontsize, color=text_color, fontweight="bold", zorder=4)


def draw_arrow(ax, x1, y1, x2, y2):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color="#444444", lw=1.5),
        zorder=2,
    )


fig, ax = plt.subplots(figsize=(10, 9))
ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis("off")
fig.patch.set_facecolor("#F7F9FC")

# Cores inspiradas nos ícones AWS
AWS_ORANGE = "#FF9900"
AWS_PURPLE = "#7B2D8B"
AWS_BLUE = "#232F3E"
AWS_GREEN = "#3F8624"
AWS_RED = "#D13212"
AWS_TEAL = "#1A9C3E"
LAMBDA_COLOR = "#E77B17"

# Cliente
draw_box(ax, 5, 9.0, 2.5, 0.8, "Cliente", "#4A90D9", fontsize=12)

# API Gateway
draw_box(ax, 5, 7.5, 3.2, 0.8, "API Gateway\n(HTTP POST /matricula)", AWS_PURPLE, fontsize=10)

# Lambda
draw_box(ax, 5, 5.8, 3.4, 1.0, "AWS Lambda\nlambda_function.py", LAMBDA_COLOR, fontsize=10)

# DynamoDB
draw_box(ax, 2.0, 3.8, 2.8, 0.85, "DynamoDB\nTabela: matriculas", AWS_BLUE, fontsize=9)

# SQS
draw_box(ax, 5.0, 3.8, 2.8, 0.85, "Amazon SQS\nFila: fila-matriculas", AWS_RED, fontsize=9)

# CloudWatch
draw_box(ax, 8.0, 3.8, 2.8, 0.85, "CloudWatch Logs\n/aws/lambda/...", AWS_GREEN, fontsize=9)

# Setas verticais
draw_arrow(ax, 5, 8.6, 5, 7.9)
draw_arrow(ax, 5, 7.1, 5, 6.3)

# Setas da Lambda para os serviços
draw_arrow(ax, 3.9, 5.35, 2.5, 4.22)
draw_arrow(ax, 5.0, 5.35, 5.0, 4.22)
draw_arrow(ax, 6.1, 5.35, 7.5, 4.22)

# Rótulos das setas
ax.text(2.8, 4.85, "1. Persistir\n    (idempotente)", fontsize=7.5, color="#333333", ha="center")
ax.text(5.9, 4.85, "2. Publicar evento\n    (após DynamoDB)", fontsize=7.5, color="#333333", ha="center")
ax.text(7.9, 4.85, "3. Logs automáticos", fontsize=7.5, color="#333333", ha="center")

# Título
ax.text(5, 9.75, "Arquitetura – Sistema de Matrícula Distribuída",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#232F3E")

# Legenda de idempotência
legend_text = (
    "Idempotência: request_id + ConditionExpression(attribute_not_exists) no DynamoDB\n"
    "garante que requisições duplicadas retornem HTTP 409 sem criar registros duplicados."
)
ax.text(5, 0.55, legend_text, ha="center", va="center", fontsize=8,
        color="#555555", style="italic",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#EEF2F7", edgecolor="#CCCCCC"))

out_path = os.path.join(os.path.dirname(__file__), "arquitetura.png")
plt.tight_layout()
plt.savefig(out_path, dpi=150, bbox_inches="tight")
print(f"Diagrama salvo em: {out_path}")
