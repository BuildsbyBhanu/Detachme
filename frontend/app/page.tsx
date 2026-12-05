"use client";
import Link from "next/link";
import {
  Shield,
  Mail,
  Search,
  Trash2,
  CheckCircle,
  AlertTriangle,
  ArrowRight,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white dark:bg-gray-950">
      {/* Header */}
      <header className="border-b border-gray-200 dark:border-gray-800 bg-white/80 dark:bg-gray-950/80 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-blue-600" />
            <span className="text-xl font-bold text-gray-900 dark:text-white">
              DETACHME
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-6">
            <a
              href="#how-it-works"
              className="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
            >
              How It Works
            </a>
            <a
              href="#features"
              className="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
            >
              Features
            </a>
            <a
              href="#faq"
              className="text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
            >
              FAQ
            </a>
            <Link
              href="/login"
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
            >
              Get Started
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="py-20 sm:py-32">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-gray-900 dark:text-white tracking-tight mb-6">
            Take Back Control of Your{" "}
            <span className="text-blue-600">Digital Identity</span>
          </h1>
          <p className="text-lg sm:text-xl text-gray-600 dark:text-gray-400 max-w-2xl mx-auto mb-8">
            Discover where your email is connected, identify unwanted
            communications, and take control of your digital footprint.
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              href="/login"
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-semibold transition-all duration-200 transform hover:scale-105"
            >
              Scan My Email
              <ArrowRight className="h-5 w-5" />
            </Link>
            <a
              href="#features"
              className="inline-flex items-center gap-2 border border-gray-300 dark:border-gray-700 hover:border-gray-400 dark:hover:border-gray-600 text-gray-700 dark:text-gray-300 px-6 py-3 rounded-lg font-medium transition-all duration-200"
            >
              Explore Features
            </a>
          </div>
          <p className="mt-4 text-sm text-gray-500 dark:text-gray-500">
            Secure, private, and open-source • No data sold to third parties
          </p>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-20 bg-gray-50 dark:bg-gray-900">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center text-gray-900 dark:text-white mb-12">
            How DETACHME Works
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                icon: Mail,
                title: "Connect Your Email",
                description:
                  "Securely connect your Gmail account with read-only access using Google OAuth.",
              },
              {
                icon: Search,
                title: "Discover & Analyze",
                description:
                  "Our engine analyzes your emails to find account registrations and identify spam sources.",
              },
              {
                icon: Trash2,
                title: "Take Action",
                description:
                  "Review results, manage cleanup tasks, and start detaching from unwanted services.",
              },
            ].map((step, index) => (
              <div key={index} className="bg-white dark:bg-gray-950 p-6 rounded-xl shadow-sm border border-gray-200 dark:border-gray-800">
                <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900 rounded-lg flex items-center justify-center mb-4">
                  <step.icon className="h-6 w-6 text-blue-600 dark:text-blue-400" />
                </div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                  {step.title}
                </h3>
                <p className="text-gray-600 dark:text-gray-400">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center text-gray-900 dark:text-white mb-12">
            Powerful Features
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {[
              {
                icon: Shield,
                title: "Account Discovery",
                description:
                  "Find all the websites and services associated with your email address by analyzing registration confirmations, welcome emails, and verification messages.",
                features: [
                  "Search through email history",
                  "Identify accounts by service category",
                  "Track confidence levels",
                  "Export discovery results",
                ],
              },
              {
                icon: AlertTriangle,
                title: "Spam Intelligence",
                description:
                  "Understand which companies are sending you unwanted communications. Categorize emails into loan ads, job offers, promotions, and suspicious messages.",
                features: [
                  "Smart email classification",
                  "Sender intelligence reports",
                  "Communication trends",
                  "Privacy-focused analysis",
                ],
              },
              {
                icon: CheckCircle,
                title: "Privacy First",
                description:
                  "Your privacy is our top priority. We only read your emails when you grant permission and never store sensitive content unnecessarily.",
                features: [
                  "Read-only Gmail access",
                  "No password storage",
                  "Encrypted credentials",
                  "Local-first architecture",
                ],
              },
              {
                icon: Trash2,
                title: "Account Cleanup",
                description:
                  "Manage your digital cleanup with organized task tracking and helpful resources for each discovered service.",
                features: [
                  "Track cleanup progress",
                  "Access deletion instructions",
                  "Save notes and actions",
                  "Open source and auditable",
                ],
              },
            ].map((feature, index) => (
              <div
                key={index}
                className="bg-white dark:bg-gray-950 p-6 rounded-xl shadow-sm border border-gray-200 dark:border-gray-800"
              >
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 bg-blue-100 dark:bg-blue-900 rounded-lg flex items-center justify-center flex-shrink-0">
                    <feature.icon className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                      {feature.title}
                    </h3>
                    <p className="text-gray-600 dark:text-gray-400 mb-4">
                      {feature.description}
                    </p>
                    <ul className="space-y-2">
                      {feature.features.map((item, idx) => (
                        <li
                          key={idx}
                          className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400"
                        >
                          <CheckCircle className="h-4 w-4 text-green-500 flex-shrink-0" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Privacy Section */}
      <section className="py-20 bg-gray-50 dark:bg-gray-900">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
            <div>
              <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-6">
                Your Data Stays Local
              </h2>
              <p className="text-gray-600 dark:text-gray-400 mb-6">
                DETACHME runs entirely on your machine. Your email credentials
                and scan results never leave your computer unless you choose to
                sync them.
              </p>
              <ul className="space-y-4">
                {[
                  "Gmail API access is read-only via OAuth",
                  "OAuth tokens are encrypted locally",
                  "Scan results stored in your local PostgreSQL database",
                  "No cloud dependency for core functionality",
                ].map((item, index) => (
                  <li
                    key={index}
                    className="flex items-center gap-3 text-gray-700 dark:text-gray-300"
                  >
                    <CheckCircle className="h-5 w-5 text-green-500" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
            <div className="bg-white dark:bg-gray-950 p-8 rounded-xl border border-gray-200 dark:border-gray-800">
              <div className="flex items-center gap-3 mb-4">
                <Shield className="h-6 w-6 text-blue-600" />
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Security First
                </h3>
              </div>
              <p className="text-gray-600 dark:text-gray-400 mb-4">
                We use industry-standard security practices including bcrypt
                password hashing, encrypted OAuth token storage, and strict CORS
                policies.
              </p>
              <div className="text-sm text-gray-500 dark:text-gray-500">
                Open source codebase means anyone can audit our security
                implementation.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section id="faq" className="py-20">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center text-gray-900 dark:text-white mb-12">
            Frequently Asked Questions
          </h2>
          <div className="space-y-6">
            {[
              {
                q: "What does DETACHME actually do?",
                a: "DETACHME helps you discover where your email address has been used to create accounts, identifies companies sending you unwanted communications, and provides tools to manage and clean up your digital presence.",
              },
              {
                q: "Is my email data safe?",
                a: "Yes. We use the official Gmail API with OAuth authentication, request read-only permissions, and never store complete email bodies. All scan results are stored locally in your own database.",
              },
              {
                q: "Can DETACHME find every website I have an account with?",
                a: "We cannot claim universal coverage. DETACHME discovers accounts based on email evidence we can analyze. The more communication you have had with a service, the better the results. This is an important limitation.",
              },
              {
                q: "Does this work with email providers other than Gmail?",
                a: "Currently DETACHME focuses on Gmail integration via Google OAuth. Future versions may support additional providers like Outlook, Yahoo, or generic IMAP-based access.",
              },
              {
                q: "Will DETACHME automatically delete my accounts?",
                a: "No. We never automatically delete accounts, unsubscribe from services, or take actions without your explicit confirmation. You remain in control of all decisions.",
              },
            ].map((faq, index) => (
              <div
                key={index}
                className="border border-gray-200 dark:border-gray-800 rounded-lg p-6"
              >
                <h3 className="font-semibold text-gray-900 dark:text-white mb-2">
                  {faq.q}
                </h3>
                <p className="text-gray-600 dark:text-gray-400">{faq.a}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-blue-600 dark:bg-blue-700">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl font-bold text-white mb-4">
            Ready to Detach?
          </h2>
          <p className="text-blue-100 text-lg mb-8">
            Start scanning your email today and take back control of your
            digital identity.
          </p>
          <Link
            href="/login"
            className="inline-flex items-center gap-2 bg-white text-blue-600 hover:bg-gray-100 px-6 py-3 rounded-lg font-semibold transition-all duration-200"
          >
            Get Started Free
            <ArrowRight className="h-5 w-5" />
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-50 dark:bg-gray-900 py-12 border-t border-gray-200 dark:border-gray-800">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <Shield className="h-5 w-5 text-blue-600" />
                <span className="font-bold text-gray-900 dark:text-white">
                  DETACHME
                </span>
              </div>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Open-source digital identity management tool.
              </p>
            </div>
            {[
              {
                title: "Product",
                links: ["Features", "Security", "Roadmap"],
              },
              {
                title: "Legal",
                links: ["Privacy Policy", "Terms of Service"],
              },
              {
                title: "Support",
                links: ["Documentation", "FAQ", "GitHub"],
              },
            ].map((col, index) => (
              <div key={index}>
                <h4 className="font-semibold text-gray-900 dark:text-white mb-4">
                  {col.title}
                </h4>
                <ul className="space-y-2">
                  {col.links.map((link, linkIndex) => (
                    <li key={linkIndex}>
                      <a
                        href="#"
                        className="text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
                      >
                        {link}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <div className="mt-12 pt-8 border-t border-gray-200 dark:border-gray-800 text-center text-sm text-gray-600 dark:text-gray-400">
            © 2024 DETACHME. Open source under MIT License.
          </div>
        </div>
      </footer>
    </div>
  );
}