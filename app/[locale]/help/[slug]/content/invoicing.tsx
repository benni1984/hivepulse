import type HelpScreenshot from '@/components/HelpScreenshot';

export default function InvoicingContentEn({ Screenshot }: { Screenshot: typeof HelpScreenshot }) {
  void Screenshot;
  return (
    <>
      <section className="help-section">
        <h2 className="help-section-title">What the invoicing area is</h2>
        <p>Under <strong>Dashboard → Invoices</strong> you write French invoices and credit notes for the shop, the market, the restaurant or the cooperative you sell to, and download them as <strong>Factur-X</strong>: a readable PDF with the electronic invoice (EN 16931 XML) inside it. The PDF itself is always in French.</p>
        <p>It exists on the website only, on purpose: an invoice is made at a desk, not in front of a hive. The apps have no invoicing screen. For now it is valid for France only, and it is not tax or legal advice.</p>
        <p><strong>HivePulse makes the file, it does not send it.</strong> It is not an approved e-invoicing platform. You upload the PDF to your own platform or hand it to your accountant. The <strong>E-invoicing</strong> entry in the dashboard menu explains what is changing in France and what to look for in a platform.</p>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Set up once</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Fill in the Company tab</strong>
              <p>Name, address and SIRET are required before the first invoice; add the VAT number, bank details, a logo and the colours if you like. If you do not charge VAT (franchise en base de TVA), tick that box and every price is taken as it is. Here you also choose the invoice numbers: prefix, a count that starts again each year or runs on, the number of digits and, if you already issued invoices elsewhere, the first number. Once the year has an invoice, the format stays until next year. Changing these details later never changes invoices you already made.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Add customers</strong>
              <p>Under <strong>Customers</strong> keep the shops and cooperatives you invoice often. You can also type a customer straight into an invoice and tick the box to save it.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Add products</strong>
              <p>Under <strong>Products</strong> store what you sell, such as honey by jar size, wax, swarms or pollination, with unit, VAT rate and price. Type the price without or with VAT, the other one is calculated.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Write an invoice</h2>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Press New invoice</strong>
              <p>Pick a saved customer, or press <strong>New customer</strong> and type one, then set the dates. The delivery date defaults to the invoice date and the due date follows your payment term.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Add the lines</strong>
              <p>Your saved products are listed: enter a quantity for each one you sell. For anything else, press <strong>Enter a new product</strong> and type the line with quantity, unit, VAT rate and price. VAT is worked out per rate on the sum of the lines, so totals do not drift by a cent. You type the rate yourself; it must be one the French e-invoicing rules accept. A 0 % line needs the reason why no VAT is charged. Numbers follow the dates: an invoice cannot be dated before your last one, or in the future.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Check the preview, then create</strong>
              <p>The preview shows your details and updates as you type. Once created, the invoice gets the next number of the year, for example FA-2026-0001.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">4</span>
            <div className="help-step-body">
              <strong>Download it</strong>
              <p>Open the invoice and download the PDF (Factur-X) or the XML on its own.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Correct a mistake</h2>
        <p>An issued invoice is <strong>never changed or deleted</strong>, and there is one number sequence for invoices and credit notes together. A mistake is corrected with a credit note (avoir), numbered AV-… .</p>
        <ol className="help-steps">
          <li>
            <span className="help-step-num">1</span>
            <div className="help-step-body">
              <strong>Open the invoice</strong>
              <p>On the invoice page, under Credit note, give the reason (motif).</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">2</span>
            <div className="help-step-body">
              <strong>Choose what to take back</strong>
              <p>Pick the lines and quantities. A credit note can never take back more than what is left of the invoice.</p>
            </div>
          </li>
          <li>
            <span className="help-step-num">3</span>
            <div className="help-step-body">
              <strong>Create the credit note</strong>
              <p>Then issue a new, correct invoice if needed.</p>
            </div>
          </li>
        </ol>
      </section>

      <section className="help-section">
        <h2 className="help-section-title">Keep a copy</h2>
        <p>HivePulse is not a certified archive, and the legal retention period (usually ten years in France) is yours. At the bottom of the Invoices tab you can download <strong>everything as a ZIP</strong>: every invoice and credit note as Factur-X PDF and XML, plus a file that lets you restore it, also into another account. Importing only adds what is missing.</p>
        <p>Deleting your account deletes the invoices with it, and the app asks you to back them up first.</p>
      </section>
    </>
  );
}
