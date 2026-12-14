#!/bin/bash
# Activate NVM with Node.js v24 for Market Wizard Phase 2
# This ensures consistent Node.js version (v24) across runs

# Source NVM if available
if [ -s "/home/hardworker/.nvm/nvm.sh" ]; then
    export NVM_DIR="/home/hardworker/.nvm"
    . "$NVM_DIR/nvm.sh"
    
    # Ensure we're using v24.22.3 (or latest 24.x if available)
    nvm use 24.22.3 || {
        echo "⚠️  Could not activate Node.js v24. Available versions:"
        nvm list
        exit 1
    }
fi

# Verify we're using the correct version
NODE_VERSION=$(node --version)
if [[ ! "$NODE_VERSION" =~ ^v24 ]]; then
    echo "⚠️  Warning: Node.js version is $NODE_VERSION (expected v24.x)"
    echo "Running with available version..."
fi

# Export npm configuration for Pi Durable (if needed)
export NODE_ENV="development"

echo "✅ Ready to use Node.js $(node --version)"
echo "   NVM active: $(which node)"
