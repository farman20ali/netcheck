# Homebrew Packaging

## Install
```bash
brew tap farman20ali/netcheck https://github.com/farman20ali/netcheck
brew install netcheck
```

## Update
```bash
brew upgrade netcheck
```

## Uninstall
```bash
brew uninstall netcheck
brew untap farman20ali/netcheck
```

## For Maintainers
Formula is located directly in this repository at `Formula/netcheck.rb` (mirrored from `packaging/homebrew/netcheck.rb`).

To update the formula from PyPI automatically (no separate tap repo needed):
```bash
python3 publish_packages.py --homebrew
```

To update manually:
1. Update `url` to new PyPI tarball URL
2. Update `sha256` (run: `curl -sL <url> | sha256sum`)
3. Test: `brew install --build-from-source ./Formula/netcheck.rb`
4. Commit and push `Formula/netcheck.rb` and `packaging/homebrew/netcheck.rb` to `main`
