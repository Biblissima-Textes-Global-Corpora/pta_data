<?xml version="1.0" encoding="UTF-8"?>
<!-- Adapter: pta_data -> Biblissima profile. Generic rules live in ../common/normalize.xsl; header lists of people, places and organisations become notes (../modules/lists-to-notes.xsl). app/rdg keep the main reading; the editors listed in sourceDesc are in respStmt. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:tei="http://www.tei-c.org/ns/1.0" xmlns="http://www.tei-c.org/ns/1.0" exclude-result-prefixes="tei">
  <xsl:import href="../common/normalize.xsl"/>
  <xsl:import href="../modules/lists-to-notes.xsl"/>
  <!-- PTA: CC-BY fallback for files whose header states no licence (maintainers); version 4.0 assumed -->
  <xsl:param name="licence-target" select="'https://creativecommons.org/licenses/by/4.0/'"/>
  <xsl:param name="licence-label" select="'CC BY'"/>
</xsl:stylesheet>
