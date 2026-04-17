// Wait for DOM to load
document.addEventListener('DOMContentLoaded', function() {
    const districtSelect = document.getElementById('district');
    const officeSelect = document.getElementById('office');
    const officeDetails = document.getElementById('office-details');
    const addressSpan = document.getElementById('address');
    const coordinatesSpan = document.getElementById('coordinates');
    const navigateBtn = document.getElementById('navigate-btn');
    
    let currentOffice = null;
    
    // Load districts on page load
    loadDistricts();
    
    // Listen for district selection
    districtSelect.addEventListener('change', function() {
        const districtId = this.value;
        if (districtId) {
            loadOffices(districtId);
            officeDetails.style.display = 'none';
            officeSelect.disabled = false;
        } else {
            officeSelect.innerHTML = '<option value="">Choose a district first...</option>';
            officeSelect.disabled = true;
            officeDetails.style.display = 'none';
        }
    });
    
    // Navigate button click
    navigateBtn.addEventListener('click', function() {
        if (currentOffice) {
            const mapsUrl = `https://www.google.com/maps?q=${currentOffice.latitude},${currentOffice.longitude}`;
            window.open(mapsUrl, '_blank');
        }
    });
    
    // Load all districts
    function loadDistricts() {
        showLoading('district');
        
        fetch('/api/districts')
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(districts => {
                districtSelect.innerHTML = '<option value="">Choose a district...</option>';
                if (districts.length === 0) {
                    districtSelect.innerHTML = '<option value="">No districts found</option>';
                    showError('No districts available. Please contact administrator.');
                    return;
                }
                
                districts.forEach(district => {
                    const option = document.createElement('option');
                    option.value = district.id;
                    option.textContent = district.district_name;
                    districtSelect.appendChild(option);
                });
                
                hideLoading('district');
            })
            .catch(error => {
                console.error('Error loading districts:', error);
                districtSelect.innerHTML = '<option value="">Error loading districts</option>';
                showError('Failed to load districts. Please refresh the page. Error: ' + error.message);
                hideLoading('district');
            });
    }
    
    // Load offices for selected district
    function loadOffices(districtId) {
        showLoading('office');
        officeSelect.innerHTML = '<option value="">Loading offices...</option>';
        
        fetch(`/api/offices/${districtId}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(offices => {
                officeSelect.innerHTML = '<option value="">Select an office...</option>';
                if (offices.length === 0) {
                    officeSelect.innerHTML = '<option value="">No offices found in this district</option>';
                    officeSelect.disabled = true;
                    hideLoading('office');
                    return;
                }
                
                offices.forEach(office => {
                    const option = document.createElement('option');
                    option.value = office.id;
                    option.textContent = office.office_name;
                    officeSelect.appendChild(option);
                });
                
                officeSelect.disabled = false;
                
                // Store offices data for quick access
                window.officesData = offices;
                
                // Add change event listener for office selection
                officeSelect.onchange = function() {
                    const officeId = parseInt(this.value);
                    const office = window.officesData.find(o => o.id === officeId);
                    if (office) {
                        displayOfficeDetails(office);
                    }
                };
                
                hideLoading('office');
            })
            .catch(error => {
                console.error('Error loading offices:', error);
                officeSelect.innerHTML = '<option value="">Error loading offices</option>';
                officeSelect.disabled = true;
                showError('Failed to load offices. Please try again. Error: ' + error.message);
                hideLoading('office');
            });
    }
    
    // Display office details
    function displayOfficeDetails(office) {
        currentOffice = office;
        addressSpan.textContent = office.address || 'Address not available';
        coordinatesSpan.textContent = `${office.latitude}, ${office.longitude}`;
        officeDetails.style.display = 'block';
        
        // Scroll to details
        officeDetails.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
    
    // Show loading indicator
    function showLoading(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.classList.add('loading');
        }
    }
    
    // Hide loading indicator
    function hideLoading(elementId) {
        const element = document.getElementById(elementId);
        if (element) {
            element.classList.remove('loading');
        }
    }
    
    // Helper function to show error message
    function showError(message) {
        // Create error alert if it doesn't exist
        let errorDiv = document.querySelector('.alert-error');
        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'alert alert-error';
            const selectionCard = document.querySelector('.selection-card');
            if (selectionCard) {
                selectionCard.insertBefore(errorDiv, selectionCard.firstChild);
            } else {
                document.body.insertBefore(errorDiv, document.body.firstChild);
            }
        }
        errorDiv.textContent = message;
        errorDiv.style.display = 'block';
        
        // Hide after 5 seconds
        setTimeout(() => {
            errorDiv.style.display = 'none';
        }, 5000);
    }
    
    // Add CSS for loading state
    const style = document.createElement('style');
    style.textContent = `
        .loading {
            opacity: 0.6;
            pointer-events: none;
        }
        .alert-error {
            background: #fed7d7;
            color: #742a2a;
            padding: 12px;
            border-radius: 8px;
            margin-bottom: 20px;
            border-left: 4px solid #f56565;
            display: none;
        }
    `;
    document.head.appendChild(style);
});
