# Publishing to Power BI Service

> **Licensing:** publishing to a shared workspace needs a Power BI **Pro** or Fabric licence, usually through an employer or school account. With a free personal account, you can publish to *My workspace* only if your tenant allows it. **Don't use "Publish to web"** with company data: it makes the report public. For a portfolio, screenshots and a PDF export are enough.

## Steps (if you have access)
1. **Home ▸ Publish ▸** choose a workspace.
2. In the Service, open the **semantic model ▸ Settings**:
   - **Data source credentials:** the source is a local folder, so scheduled refresh needs an **on-premises data gateway** (personal mode) on the PC that holds `data/processed/`.
   - **Scheduled refresh:** daily, at a time after the pipeline runs.
3. **Row-level security:** semantic model ▸ **Security** ▸ add users or groups to `Country Manager`. In production, replace the hard-coded country with a mapping table:
   ```DAX
   // table UserCountry[email, country]; relate UserCountry[country] to dim_store[country]
   // role filter on UserCountry:
   [email] = USERPRINCIPALNAME ()
   ```
4. **Endorsement:** mark the model as *Promoted* once the reconciliation checklist passes.
5. **App:** create a workspace app for business users, with the QA page hidden.

## Before publishing: checklist
- [ ] All 36 reconciliation rows pass.
- [ ] No personal data in the model (customer names and addresses are excluded by design).
- [ ] Data-source note in the report footer.
- [ ] Performance Analyzer: no visual slower than about 2 seconds (the ABC visual is the most likely suspect).
