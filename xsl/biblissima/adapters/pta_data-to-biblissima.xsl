<?xml version="1.0" encoding="UTF-8"?>
<!-- Adapter: pta_data -> Biblissima profile. Generic rules live in ../common/normalize.xsl; header lists of people, places and organisations become notes (../modules/lists-to-notes.xsl). the critical apparatus becomes lemma + apparatus note (see normalize.xsl), here with the sigla of the lemma too; the editors listed in sourceDesc are in respStmt. -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:tei="http://www.tei-c.org/ns/1.0" xmlns="http://www.tei-c.org/ns/1.0" exclude-result-prefixes="tei xs">
  <xsl:import href="../common/normalize.xsl"/>
  <xsl:import href="../modules/lists-to-notes.xsl"/>
  <!-- PTA: CC-BY fallback for files whose header states no licence (maintainers); version 4.0 assumed -->
  <!-- the editor's preface (German or English) is not part of the text: it is dropped -->
  <xsl:template match="tei:div[@type = 'praefatio']"/>
  <xsl:param name="app-lem-sigla" select="true()" as="xs:boolean"/>
  <xsl:param name="licence-target" select="'https://creativecommons.org/licenses/by/4.0/'"/>
  <xsl:param name="licence-label" select="'CC BY'"/>
</xsl:stylesheet>
