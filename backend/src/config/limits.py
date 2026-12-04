import os

# Regras de negócio para upload/processamento de PDFs.
# O limite de páginas existe para manter extração + embeddings dentro de um
# orçamento previsível de CPU e memória. Ajuste via variáveis de ambiente.
MAX_PDF_SIZE_MB = int(os.getenv("MAX_PDF_SIZE_MB", "20"))
MAX_PDF_SIZE_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024
MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "300"))
