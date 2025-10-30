[![Community-Project][href:banner]][href:dynova]

[![Lark][href:badge:language:lark]][href:gh:repository]
[![NRQL][href:badge:language:nrql]][href:gh:repository]

# New Relic NRQL Grammar

This repository contains the Lark grammar for New Relic Query Language
([NRQL ↗][href:nrql]). NRQL Grammar is used as reference to implement syntax
highlighting and other tools for NRQL built by [Dynova][href:dynova].

## ✨ Features

- ✅ NRQL grammar implemented in [Lark ↗][href:gh:lark-parser]

## 🚀 Getting Started

To use the NRQL grammar with Lark, you can load it as follows:

```python
from lark import Lark

with open("nrql.lark", "r") as grammar_file:
    nrql_grammar = grammar_file.read()

parser = Lark(nrql_grammar, start='query_nrql', parser='lalr')

# Example NRQL query
query = "SELECT count(*) FROM Transaction WHERE appName = 'MyApp' SINCE 1 hour ago"
tree = parser.parse(query)

print(tree.pretty())
```

Try it out in the [Lark parser IDE ↗][href:lark-parser-ide]

## 📝 Release Notes

All changes are listed in our [change log ↗][href:changelog].

## 🤝 Contributing

Contributions are greatly appreciated. Check the
[contribution guidelines ↗][href:contributing] for more information.

Please fork this repository and open a pull request to make grammar tweaks,
add support for other subgrammars etc.

## 👥 Contributors

See the list of contributors in our [contributors page ↗][href:contributors].

## 📖 Code of Conduct

> Please note that this project is published with a Code of Conduct for
> collaborators. By participating in this project, you agree to abide by its
> terms.

For more information, please refer to the
[Code of Conduct ↗][href:code_of_conduct].

## 📜 License

This project is licensed under the terms of the Apache-2.0 license. See the
[LICENSE ↗][href:license] file.

## ⚠️ Disclaimer

This project is not affiliated with or endorsed by New Relic, Inc.
The NRQL grammar is provided as-is without any warranty of any kind.

[href:dynova]: https://dynova.io
[href:banner]: https://gitlab.com/softbutterfly/open-source/open-source-office/-/raw/master/assets/dynova/dynova-open-source--banner--community-project.png
[href:gh:repository]: https://github.com/dynovaio/newrelic-sb-nrql-grammar.git
[href:badge:language:lark]: https://img.shields.io/badge/Language-Lark-blue.svg?maxAge=2592000&style=flat-square
[href:badge:language:nrql]: https://img.shields.io/badge/Language-NRQL-00ac69.svg?maxAge=2592000&style=flat-square
[href:nrql]: https://docs.newrelic.com/docs/nrql/get-started/introduction-nrql-new-relics-query-language/
[href:gh:lark-parser]: https://github.com/lark-parser/lark
[href:lark-parser-ide]: https://lark-parser.github.io/ide/
[href:contributing]: https://github.com/dynovaio/newrelic-sb-nrql-grammar/blob/master/CONTRIBUTING.md
[href:contributors]: https://github.com/dynovaio/newrelic-sb-nrql-grammar/graphs/contributors
[href:changelog]: https://github.com/dynovaio/newrelic-sb-nrql-grammar/blob/master/CHANGELOG.md
[href:code_of_conduct]: https://github.com/dynovaio/newrelic-sb-nrql-grammar/blob/master/CODE_OF_CONDUCT.md
[href:license]: https://github.com/dynovaio/newrelic-sb-nrql-grammar/blob/master/LICENSE.txt
