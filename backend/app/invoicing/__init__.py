"""French invoices and credit notes as Factur-X PDFs.

`calc` has the arithmetic, `pdf` draws the invoice, `facturx_xml` builds the EN 16931 data and
embeds it. All three came over from the standalone tool that Emilie tested, with the arithmetic
and the layout unchanged; the router is `app.routers.invoices`.
"""
