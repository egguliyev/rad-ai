echo "=== Rad AI Environment Check ==="
echo ""
echo "Python: $(python3 --version)"
echo "Pip: $(pip3 --version | cut -d' ' -f1-2)"
echo "Node: $(node --version)"
echo "NPM: $(npm --version)"
echo "Git: $(git --version)"
echo ""
echo "Project directory:"
ls -la ~/RadAI/
echo ""
echo "Virtual environment:"
if [ -d "$HOME/RadAI/venv" ]; then
    echo "✓ venv exists"
else
    echo "✗ venv not found"
fi
 
