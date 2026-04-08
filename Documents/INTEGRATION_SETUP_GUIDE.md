# Integration Setup Guide

## New Features Added

### 1. Provider Selection (Jira / TFS)
- **Location**: Sidebar → "Setup Integration" button
- **Features**: 
  - Choose between Jira and TFS/Azure DevOps
  - Form-based configuration with validation
  - Test connection before saving

### 2. Connection Editing After Initial Setup
- **Location**: Export UI → "Edit Connection" button
- **Features**:
  - Modify existing connection settings
  - Re-test connections
  - Switch between providers

## How to Use

### Initial Setup
1. **Open the app**: `streamlit run app/ui/streamlit_app.py`
2. **In the sidebar**, look for "🔗 Integrations" section
3. **Click "⚙️ Setup Integration"**
4. **Select your provider**: Jira or TFS/Azure DevOps
5. **Fill in the connection details**:
   - **Jira**: URL, Email, API Token, Project Key
   - **TFS**: URL, Username, PAT Token, Project Name
6. **Click "Save & Test Connection"**
7. **Verify the connection works**

### Editing Existing Connections
1. **Go to Phase 3** (Test Case Generation)
2. **Click "📤 Export"**
3. **Select "Integration Export"**
4. **Click "⚙️ Edit Connection"**
5. **Modify settings and test again**

### Using in Export
1. **Generate test cases** in Phase 3
2. **Click "📤 Export"**
3. **Select "Integration Export"**
4. **Choose your configured provider**
5. **Select export type** (Test Cases Only or Scenarios + Test Cases)
6. **Click "🚀 Export to Integration"**

## Files Modified

### New Files
- `app/ui/connection_manager.py` - Connection management UI component
- `test_integration_setup.py` - Test script for new features
- `INTEGRATION_SETUP_GUIDE.md` - This guide

### Modified Files
- `app/ui/streamlit_app.py` - Added integration setup UI and provider selection

## Configuration

The connection settings are stored in session state and can be persisted by updating your `config/config.yaml`:

```yaml
integrations:
  enabled: true
  jira:
    enabled: true
    url: "https://your-domain.atlassian.net"
    username: "your-email@company.com"
    password: "your-api-token"
    project_key: "TEST"
  tfs:
    enabled: false
    url: ""
    username: ""
    password: ""
    project_key: ""
```

## Testing

Run the test to verify everything works:
```bash
python test_integration_setup.py
```

## Troubleshooting

### Connection Test Fails
1. **Check credentials** - Ensure API tokens are valid
2. **Verify URLs** - Make sure URLs are accessible
3. **Check project keys** - Ensure project exists and you have access

### Provider Not Showing
1. **Check sidebar** - Look for "🔗 Integrations" section
2. **Configure first** - Use "⚙️ Setup Integration" button
3. **Test connection** - Ensure connection is valid

### Export Issues
1. **Test connection first** - Use "Test Connection" button
2. **Check permissions** - Ensure you can create issues in the target system
3. **Review error messages** - Check the expandable error details