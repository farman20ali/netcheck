class Netcheck < Formula
  include Language::Python::Virtualenv

  desc "Lightweight network connectivity checker — TCP, DNS, HTTP, SSL, ping, traceroute, WHOIS"
  homepage "https://github.com/farman20ali/netcheck"
  url "https://files.pythonhosted.org/packages/source/n/netcheckx/netcheckx-3.0.0.tar.gz"
  sha256 "4d067ea81feb9e68d279aaf1571b3c00cb5ec1de651f29b12c3ee0b33d105f4b"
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
