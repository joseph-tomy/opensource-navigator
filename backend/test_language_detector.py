from analyzers.language_detector import detect_languages

if __name__ == "__main__":
    extensions = {
        ".py": 12,
        ".js": 6,
        ".tsx": 3,
        ".md": 2,
        ".xyz": 5
    }

    languages = detect_languages(extensions)
    print(languages)