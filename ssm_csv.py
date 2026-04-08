import os
import csv
import numpy as np


class SSMService:

    def __init__(self):
        self.subfolder_data = {}
        self.all_wavelengths = set()

    # ✅ Find files (fixed indentation + optimized)
    def find_ssm_files(self, folder_path):
        valid_ext = ('.ssm', '.SSM', '.txt', '.dat', '.csv')
        return [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if f.endswith(valid_ext)
        ]

    # Detect valid file
    def detect_file_format(self, file_path):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = [l.strip() for l in f if l.strip() and not l.startswith('#')]

        count = 0
        for l in lines[:10]:
            parts = l.replace(',', ' ').replace('\t', ' ').split()
            if len(parts) >= 2:
                try:
                    float(parts[0])
                    float(parts[1])
                    count += 1
                except:
                    pass

        return count >= max(1, int(min(10, len(lines)) * 0.3))

    # Read file
    def read_ssm_file(self, file_path):
        nm, val = [], []

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue

                for sep in [',', '\t', ';', ' ']:
                    parts = [x for x in line.split(sep) if x]
                    if len(parts) >= 2:
                        try:
                            n = float(parts[0])
                            v = float(parts[1])
                            nm.append(n)
                            val.append(v)
                            self.all_wavelengths.add(n)
                            break
                        except:
                            pass

        return nm, val

    # ✅ PROCESS
    def process_folder(self, main_folder):

        if not os.path.isdir(main_folder):
            raise ValueError("Invalid folder path")

        self.subfolder_data.clear()
        self.all_wavelengths.clear()

        found_any_data = False

        for root, dirs, files in os.walk(main_folder):

            ssm_files = self.find_ssm_files(root)

            print("Scanning:", root)
            print("Files:", ssm_files)

            if not ssm_files:
                continue

            temp_data = {}

            for fpath in ssm_files:
                if not self.detect_file_format(fpath):
                    continue

                nm, val = self.read_ssm_file(fpath)

                for n, v in zip(nm, val):
                    temp_data.setdefault(n, []).append(v)

            if temp_data:
                # ✅ Better folder naming (avoids collisions)
                folder_name = os.path.relpath(root, main_folder)

                self.subfolder_data[folder_name] = {
                    n: float(np.mean(vs)) for n, vs in temp_data.items()
                }

                found_any_data = True

        if not found_any_data:
            raise ValueError("No valid SSM data found in folder")

        return self.subfolder_data

    # ✅ EXPORT CSV
    def export_csv(self, output_path):

        if not self.subfolder_data:
            raise ValueError("No data processed")

        all_nm = sorted(self.all_wavelengths)
        names = sorted(self.subfolder_data.keys())

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            writer.writerow(['NM'] + names)

            for n in all_nm:
                row = [f"{n:.4f}"]

                for name in names:
                    value = self.subfolder_data[name].get(n, "")
                    row.append(f"{value:.6f}" if value != "" else "")

                writer.writerow(row)

        return output_path