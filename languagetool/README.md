# LanguageTool 6.8 (unmodified)

The jars of LanguageTool 6.8 (server and English rules, from Maven Central `org.languagetool:languagetool-server`
and `language-en`, with their dependencies; a few dictionaries for other languages left out). They are kept here
because the production server cannot reach Maven Central; the image copies them to /opt/languagetool and the
worker container starts the server on port 8010 (docker-compose.yml, start-worker.sh).

LanguageTool is free software under the GNU Lesser General Public License 2.1 (https://www.gnu.org/licenses/lgpl-2.1.html);
source: https://github.com/languagetool-org/languagetool. It runs as a separate, unmodified program and is called over HTTP.
Its dependencies keep their own licences (see the jars' META-INF folders).
