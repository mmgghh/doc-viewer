DOCS ?= docs

.PHONY: serve serve-en serve-fa

serve:
	./serve-docs "$(DOCS)"

serve-en:
	./serve-docs --lang en "$(DOCS)"

serve-fa:
	./serve-docs --lang fa "$(DOCS)"
