from analyzers.file_scanner import scan_repository

if __name__ == "__main__":
    report = scan_repository(".")
    print(report)