class Netcheck < Formula
  include Language::Python::Virtualenv

  desc "Lightweight network connectivity checker — TCP, DNS, HTTP, SSL, ping, traceroute, WHOIS"
  homepage "https://github.com/farman20ali/netcheck"
  url "https://files.pythonhosted.org/packages/source/n/netcheckx/netcheckx-3.0.1.tar.gz"
  sha256 "29417e407efcca6d8a63ee06f7b8bc67846f41d3e66b03b024877b7d151d1abb"
  license "GPL-3.0-only"
  head "https://github.com/farman20ali/netcheck.git", branch: "main"

  depends_on "python@3.12"

  def install
    virtualenv_install_with_resources
  end

  test do
    system "#{bin}/netcheck", "--version"
    system "#{bin}/netcheck", "dns", "google.com"
  end
end
