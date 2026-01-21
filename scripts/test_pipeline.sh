#!/bin/bash

# Linear → GitHub → Claude Pipeline Testing Script
# This script automates the testing of pipeline components

set -e  # Exit on error

REPO="Awannaphasch2016/ss-automation"
COLOR_GREEN='\033[0;32m'
COLOR_YELLOW='\033[1;33m'
COLOR_RED='\033[0;31m'
COLOR_BLUE='\033[0;34m'
COLOR_RESET='\033[0m'

# Helper functions
print_header() {
    echo -e "\n${COLOR_BLUE}═══════════════════════════════════════════════════════════════${COLOR_RESET}"
    echo -e "${COLOR_BLUE}  $1${COLOR_RESET}"
    echo -e "${COLOR_BLUE}═══════════════════════════════════════════════════════════════${COLOR_RESET}\n"
}

print_success() {
    echo -e "${COLOR_GREEN}✓${COLOR_RESET} $1"
}

print_warning() {
    echo -e "${COLOR_YELLOW}⚠${COLOR_RESET} $1"
}

print_error() {
    echo -e "${COLOR_RED}✗${COLOR_RESET} $1"
}

print_info() {
    echo -e "${COLOR_BLUE}ℹ${COLOR_RESET} $1"
}

# Check prerequisites
check_prerequisites() {
    print_header "Checking Prerequisites"

    # Check gh CLI
    if ! command -v gh &> /dev/null; then
        print_error "GitHub CLI (gh) not found. Install from: https://cli.github.com/"
        exit 1
    fi
    print_success "GitHub CLI installed"

    # Check authentication
    if ! gh auth status &> /dev/null; then
        print_error "Not authenticated with GitHub. Run: gh auth login"
        exit 1
    fi
    print_success "GitHub CLI authenticated"

    # Check secret
    if ! gh secret list --repo $REPO | grep -q "OPENROUTER_API_KEY"; then
        print_warning "OPENROUTER_API_KEY not set"
        echo "  Set it with: gh secret set OPENROUTER_API_KEY --repo $REPO"
        echo "  Or run: ./scripts/setup_github_secret.sh"
        read -p "Continue anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        print_success "OPENROUTER_API_KEY configured"
    fi

    # Check labels
    LABELS=("prd-draft" "prd-ready-for-review" "prd-approved" "from-linear" "awaiting-claude" "implementation-in-progress")
    MISSING_LABELS=()

    for label in "${LABELS[@]}"; do
        if ! gh label list --repo $REPO | grep -q "$label"; then
            MISSING_LABELS+=("$label")
        fi
    done

    if [ ${#MISSING_LABELS[@]} -gt 0 ]; then
        print_error "Missing labels: ${MISSING_LABELS[*]}"
        echo "  Create them by running Phase 1 setup"
        exit 1
    fi
    print_success "All required labels present"
}

# Test Phase 2.1: PRD Generation
test_prd_generation() {
    print_header "Test 2.1: PRD Generation Workflow"

    print_info "Triggering workflow with test payload..."

    gh api repos/$REPO/dispatches \
        -X POST \
        -f event_type='linear-idea-created' \
        -f client_payload='{"linear_id":"TEST-AUTO-1","title":"Add user preference settings","description":"Users need a way to configure notification settings, theme, language, and timezone preferences. This should be accessible from the user menu.","linear_url":"https://linear.app/test","team_key":"TEST"}'

    print_success "Workflow triggered"

    print_info "Waiting for workflow to start (10 seconds)..."
    sleep 10

    # Get latest workflow run
    RUN_ID=$(gh run list --repo $REPO --workflow=linear-idea-to-prd.yml --limit 1 --json databaseId -q '.[0].databaseId')

    if [ -z "$RUN_ID" ]; then
        print_error "No workflow run found"
        return 1
    fi

    print_info "Workflow run ID: $RUN_ID"
    print_info "Watching workflow execution..."

    # Watch the workflow
    if gh run watch $RUN_ID --repo $REPO; then
        print_success "Workflow completed successfully"

        # Check for created issue
        print_info "Checking for created issue..."
        sleep 5

        ISSUE_NUM=$(gh issue list --repo $REPO --label "from-linear" --limit 1 --json number -q '.[0].number')

        if [ -n "$ISSUE_NUM" ]; then
            print_success "Issue #$ISSUE_NUM created"

            # Check for PR
            sleep 5
            PR_NUM=$(gh pr list --repo $REPO --label "prd-ready-for-review" --limit 1 --json number -q '.[0].number')

            if [ -n "$PR_NUM" ]; then
                print_success "PR #$PR_NUM created"

                # Check PR files
                FILES=$(gh pr view $PR_NUM --repo $REPO --json files -q '.files[].path' | grep ".claude/specs")
                FILE_COUNT=$(echo "$FILES" | wc -l)

                if [ "$FILE_COUNT" -eq 4 ]; then
                    print_success "All 4 spec files present"
                    echo "$FILES" | sed 's/^/    /'
                else
                    print_warning "Expected 4 files, found $FILE_COUNT"
                    echo "$FILES" | sed 's/^/    /'
                fi

                # Store for next test
                echo "$ISSUE_NUM" > /tmp/pipeline_test_issue.txt
                echo "$PR_NUM" > /tmp/pipeline_test_prd_pr.txt

                print_success "Test 2.1 PASSED"
                return 0
            else
                print_error "No PR created"
                return 1
            fi
        else
            print_error "No issue created"
            return 1
        fi
    else
        print_error "Workflow failed"
        print_info "View logs: gh run view $RUN_ID --repo $REPO --log"
        return 1
    fi
}

# Test Phase 2.2: Implementation Workflow
test_implementation() {
    print_header "Test 2.2: Implementation Workflow"

    # Check if we have issue/PR from previous test
    if [ ! -f /tmp/pipeline_test_issue.txt ] || [ ! -f /tmp/pipeline_test_prd_pr.txt ]; then
        print_error "No issue/PR from previous test. Run test_prd_generation first."
        return 1
    fi

    ISSUE_NUM=$(cat /tmp/pipeline_test_issue.txt)
    PRD_PR_NUM=$(cat /tmp/pipeline_test_prd_pr.txt)

    print_info "Using Issue #$ISSUE_NUM and PR #$PRD_PR_NUM"

    # Merge PRD PR
    print_info "Merging PRD PR #$PRD_PR_NUM..."
    if gh pr merge $PRD_PR_NUM --repo $REPO --squash; then
        print_success "PRD PR merged"
    else
        print_error "Failed to merge PRD PR"
        return 1
    fi

    sleep 5

    # Add prd-approved label
    print_info "Adding prd-approved label to issue #$ISSUE_NUM..."
    gh issue edit $ISSUE_NUM --repo $REPO --add-label "prd-approved"
    print_success "Label added"

    # Trigger implementation
    print_info "Triggering implementation with @claude mention..."
    gh issue comment $ISSUE_NUM --repo $REPO --body "@claude implement this"
    print_success "Implementation triggered"

    print_info "Waiting for workflow to start (15 seconds)..."
    sleep 15

    # Get latest implementation workflow run
    RUN_ID=$(gh run list --repo $REPO --workflow=claude-implement.yml --limit 1 --json databaseId -q '.[0].databaseId')

    if [ -z "$RUN_ID" ]; then
        print_error "No workflow run found"
        return 1
    fi

    print_info "Workflow run ID: $RUN_ID"
    print_info "Watching workflow execution (this may take 10-20 minutes)..."

    # Watch the workflow
    if gh run watch $RUN_ID --repo $REPO; then
        print_success "Workflow completed successfully"

        # Check for implementation PR
        print_info "Checking for implementation PR..."
        sleep 5

        IMPL_PR_NUM=$(gh pr list --repo $REPO --label "implementation-in-progress" --limit 1 --json number -q '.[0].number')

        if [ -n "$IMPL_PR_NUM" ]; then
            print_success "Implementation PR #$IMPL_PR_NUM created"

            # Show PR info
            gh pr view $IMPL_PR_NUM --repo $REPO --json title,body -q '.title'

            # Store for next test
            echo "$IMPL_PR_NUM" > /tmp/pipeline_test_impl_pr.txt

            print_success "Test 2.2 PASSED"
            return 0
        else
            print_error "No implementation PR created"
            return 1
        fi
    else
        print_error "Workflow failed"
        print_info "View logs: gh run view $RUN_ID --repo $REPO --log"
        return 1
    fi
}

# Test Phase 2.3: Cleanup Workflow
test_cleanup() {
    print_header "Test 2.3: Branch Cleanup Workflow"

    # Check if we have implementation PR
    if [ ! -f /tmp/pipeline_test_impl_pr.txt ]; then
        print_error "No implementation PR from previous test. Run test_implementation first."
        return 1
    fi

    IMPL_PR_NUM=$(cat /tmp/pipeline_test_impl_pr.txt)

    print_info "Using Implementation PR #$IMPL_PR_NUM"

    # Get branch name before merge
    BRANCH=$(gh pr view $IMPL_PR_NUM --repo $REPO --json headRefName -q '.headRefName')
    print_info "Branch: $BRANCH"

    # Merge implementation PR
    print_info "Merging implementation PR #$IMPL_PR_NUM..."
    if gh pr merge $IMPL_PR_NUM --repo $REPO --squash; then
        print_success "Implementation PR merged"
    else
        print_error "Failed to merge implementation PR"
        return 1
    fi

    print_info "Waiting for cleanup workflow (30 seconds)..."
    sleep 30

    # Check if branch was deleted
    git fetch --prune origin &> /dev/null

    if git branch -r | grep -q "$BRANCH"; then
        print_error "Branch still exists: $BRANCH"
        return 1
    else
        print_success "Branch deleted: $BRANCH"
    fi

    # Check cleanup workflow ran
    RUN_ID=$(gh run list --repo $REPO --workflow=cleanup-claude-branches.yml --limit 1 --json databaseId -q '.[0].databaseId')

    if [ -n "$RUN_ID" ]; then
        STATUS=$(gh run view $RUN_ID --repo $REPO --json conclusion -q '.conclusion')
        if [ "$STATUS" = "success" ]; then
            print_success "Cleanup workflow ran successfully"
            print_success "Test 2.3 PASSED"
            return 0
        else
            print_warning "Cleanup workflow status: $STATUS"
        fi
    else
        print_warning "Could not verify cleanup workflow"
    fi

    print_success "Test 2.3 PASSED (branch deleted)"
    return 0
}

# Test Phase 2.4: @claude Responder
test_responder() {
    print_header "Test 2.4: @claude Responder"

    print_info "Creating test issue with @claude mention..."

    ISSUE_NUM=$(gh issue create --repo $REPO \
        --title "Test: @claude responder" \
        --body "@claude What are the main components of this project? Please summarize briefly." \
        --json number -q '.number')

    print_success "Issue #$ISSUE_NUM created"

    print_info "Waiting for workflow to start (10 seconds)..."
    sleep 10

    # Get latest responder workflow run
    RUN_ID=$(gh run list --repo $REPO --workflow=claude-respond.yml --limit 1 --json databaseId -q '.[0].databaseId')

    if [ -z "$RUN_ID" ]; then
        print_error "No workflow run found"
        return 1
    fi

    print_info "Workflow run ID: $RUN_ID"
    print_info "Watching workflow execution..."

    # Watch the workflow
    if gh run watch $RUN_ID --repo $REPO; then
        print_success "Workflow completed successfully"

        # Check for Claude's response
        print_info "Checking for Claude's response..."
        sleep 5

        COMMENTS=$(gh issue view $ISSUE_NUM --repo $REPO --comments | tail -20)

        if echo "$COMMENTS" | grep -q "claude-code"; then
            print_success "Claude responded to the question"
            print_success "Test 2.4 PASSED"

            # Clean up test issue
            gh issue close $ISSUE_NUM --repo $REPO --comment "Test complete"
            print_info "Test issue closed"

            return 0
        else
            print_error "No response from Claude found"
            return 1
        fi
    else
        print_error "Workflow failed"
        print_info "View logs: gh run view $RUN_ID --repo $REPO --log"
        return 1
    fi
}

# Run all tests
run_all_tests() {
    print_header "Running All Pipeline Tests"

    PASSED=0
    FAILED=0

    # Test 2.1
    if test_prd_generation; then
        ((PASSED++))
    else
        ((FAILED++))
        print_warning "Stopping tests due to failure in Test 2.1"
        print_results
        exit 1
    fi

    # Test 2.2
    if test_implementation; then
        ((PASSED++))
    else
        ((FAILED++))
        print_warning "Stopping tests due to failure in Test 2.2"
        print_results
        exit 1
    fi

    # Test 2.3
    if test_cleanup; then
        ((PASSED++))
    else
        ((FAILED++))
    fi

    # Test 2.4
    if test_responder; then
        ((PASSED++))
    else
        ((FAILED++))
    fi

    print_results
}

print_results() {
    print_header "Test Results"

    echo -e "${COLOR_GREEN}Passed: $PASSED${COLOR_RESET}"
    echo -e "${COLOR_RED}Failed: $FAILED${COLOR_RESET}"

    if [ $FAILED -eq 0 ]; then
        echo -e "\n${COLOR_GREEN}✓ All tests passed!${COLOR_RESET}\n"
        exit 0
    else
        echo -e "\n${COLOR_RED}✗ Some tests failed${COLOR_RESET}\n"
        exit 1
    fi
}

# Main menu
show_menu() {
    echo ""
    echo "Linear → GitHub → Claude Pipeline Testing"
    echo ""
    echo "1. Check Prerequisites"
    echo "2. Test 2.1: PRD Generation"
    echo "3. Test 2.2: Implementation"
    echo "4. Test 2.3: Branch Cleanup"
    echo "5. Test 2.4: @claude Responder"
    echo "6. Run All Tests (2.1 → 2.2 → 2.3 → 2.4)"
    echo "7. Exit"
    echo ""
    read -p "Choose option [1-7]: " choice

    case $choice in
        1) check_prerequisites ;;
        2) check_prerequisites && test_prd_generation ;;
        3) check_prerequisites && test_implementation ;;
        4) check_prerequisites && test_cleanup ;;
        5) check_prerequisites && test_responder ;;
        6) check_prerequisites && run_all_tests ;;
        7) exit 0 ;;
        *) echo "Invalid option"; show_menu ;;
    esac
}

# Clean up temp files
cleanup_temp() {
    rm -f /tmp/pipeline_test_*.txt
}

# Trap exit to clean up
trap cleanup_temp EXIT

# Parse command line arguments
if [ $# -eq 0 ]; then
    show_menu
else
    case "$1" in
        check) check_prerequisites ;;
        prd) check_prerequisites && test_prd_generation ;;
        implement) check_prerequisites && test_implementation ;;
        cleanup) check_prerequisites && test_cleanup ;;
        responder) check_prerequisites && test_responder ;;
        all) check_prerequisites && run_all_tests ;;
        *)
            echo "Usage: $0 [check|prd|implement|cleanup|responder|all]"
            exit 1
            ;;
    esac
fi
