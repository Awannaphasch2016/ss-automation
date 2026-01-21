# Google Sheets Setup - Quick Reference

**One-page cheat sheet for setting up Google credentials**

---

## 🎯 Goal

Get `credentials.json` file that allows Python to write to your Google Sheets.

---

## 📋 Checklist (10 minutes)

```
[ ] 1. Create Google Cloud project
[ ] 2. Enable Google Sheets API
[ ] 3. Create Service Account
[ ] 4. Download credentials.json
[ ] 5. Share sheet with service account email
[ ] 6. Test: python test_credentials.py
```

---

## 🔗 Quick Links

| Step | URL |
|------|-----|
| **Create Project** | https://console.cloud.google.com/projectcreate |
| **Enable API** | https://console.cloud.google.com/apis/library |
| **Service Accounts** | https://console.cloud.google.com/iam-admin/serviceaccounts |

---

## 🚀 Commands

```bash
# Run interactive wizard
python setup_wizard.py

# Test credentials
python test_credentials.py

# Run automation
python meta_to_sheets.py
```

---

## ⚙️ Service Account Email Format

```
your-name@your-project-123456.iam.gserviceaccount.com
```

**Copy this email** → Share your Google Sheet with it (Editor permission)

---

## 🔐 credentials.json Location

```
/home/anak/dev/ss-automation/credentials.json
```

**Security**:
- ✅ In .gitignore (not committed to git)
- ✅ Permissions: 600 (owner read-only)
- ❌ Never share via email/Slack
- ❌ Never commit to git

---

## 🧪 Test Script Output

**Expected**:
```
✅ PASSED: credentials.json found
✅ PASSED: Valid JSON format
✅ PASSED: All required fields present
✅ PASSED: Successfully authenticated with Google
```

**If errors** → See [docs/GOOGLE_SETUP.md](GOOGLE_SETUP.md) troubleshooting

---

## 📊 Project Structure

```
ss-automation/
├── credentials.json          ← Your key file (gitignored)
├── meta_to_sheets.py         ← Main script
├── test_credentials.py       ← Test authentication
├── setup_wizard.py           ← Interactive setup
└── docs/
    └── GOOGLE_SETUP.md       ← Full guide
```

---

## 🆘 Common Errors

| Error | Solution |
|-------|----------|
| `FileNotFoundError: credentials.json` | Download key from GCP (Step 4) |
| `SpreadsheetNotFound` | Share sheet with service account email |
| `PERMISSION_DENIED` | Set permission to "Editor" |
| `Invalid JSON` | Re-download credentials file |

---

## 📚 Full Documentation

**Complete guide**: [docs/GOOGLE_SETUP.md](GOOGLE_SETUP.md)
- Detailed screenshots
- Troubleshooting section
- Security best practices
- FAQ

---

## ✅ Success Criteria

You're done when:
1. ✅ `python test_credentials.py` shows all tests passed
2. ✅ `python meta_to_sheets.py` runs without errors
3. ✅ Your Google Sheet shows new rows with ad data

---

**Need help?** See [GOOGLE_SETUP.md](GOOGLE_SETUP.md) for detailed instructions.
