.PHONY: help install test demo clean

help:  ## Tampilkan daftar perintah
	@echo "Perintah yang tersedia:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  make %-10s %s\n", $$1, $$2}'

install:  ## Pasang dependensi
	python -m pip install --upgrade pip
	pip install -r requirements.txt

test:  ## Jalankan seluruh test
	pytest -v

demo:  ## Contoh perbandingan pada data sampel
	python src/diffcsv.py data/old_sample.csv data/new_sample.csv --key id --detail

clean:  ## Hapus cache
	python tasks.py clean