(function() {
    // Function to hide specific portal cards
    function hidePortalCards() {
        try {
            // 1. Hide "Your Orders" card
            const ordersLinks = document.querySelectorAll('a[href="/my/orders"]');
            ordersLinks.forEach(link => {
                if (link.classList.contains('d-flex') && link.classList.contains('text-decoration-none')) {
                    const ordersCard = link.closest('.o_portal_index_card');
                    if (ordersCard) {
                        ordersCard.style.display = 'none';
                        console.log('"Your Orders" card hidden successfully');
                    }
                }
            });

            // 2. Hide "Your Invoices" card (with filterby=invoices)
            const invoiceLinks = document.querySelectorAll('a[href="/my/invoices?filterby=invoices"]');
            invoiceLinks.forEach(link => {
                if (link.classList.contains('d-flex') && link.classList.contains('text-decoration-none')) {
                    const invoiceCard = link.closest('.o_portal_index_card');
                    if (invoiceCard) {
                        invoiceCard.style.display = 'none';
                        console.log('"Your Invoices" card hidden successfully');
                    }
                }
            });

            // 3. Also check for just "/my/invoices" without query params
            const invoiceLinksAlt = document.querySelectorAll('a[href="/my/invoices"]');
            invoiceLinksAlt.forEach(link => {
                // Check if this card contains "Your Invoices" text
                const cardText = link.textContent || '';
                if ((cardText.includes('Your Invoices') || cardText.includes('Your invoices')) &&
                    link.classList.contains('d-flex') &&
                    link.classList.contains('text-decoration-none')) {
                    const invoiceCard = link.closest('.o_portal_index_card');
                    if (invoiceCard) {
                        invoiceCard.style.display = 'none';
                        console.log('"Your Invoices" card (alternate) hidden successfully');
                    }
                }
            });

        } catch (error) {
            console.error('Error hiding portal cards:', error);
        }
    }

    // Function to hide cards by specific title/text content
    function hideCardsByTitle() {
        try {
            // Find all portal cards
            const portalCards = document.querySelectorAll('.o_portal_index_card');

            portalCards.forEach(card => {
                // Get the text content of the card
                const cardText = card.textContent || '';

                // Check if card contains specific titles we want to hide
                const titlesToHide = [
                    'Your Orders',
                    'Your Invoices',
                    'Follow, view or pay your orders',
                    'Follow, download or pay your invoices'
                ];

                // Check if any of the titles appear in the card text
                const shouldHide = titlesToHide.some(title =>
                    cardText.includes(title)
                );

                if (shouldHide) {
                    card.style.display = 'none';
                    console.log(`Card with text "${cardText.substring(0, 50)}..." hidden`);
                }
            });
        } catch (error) {
            console.error('Error hiding cards by title:', error);
        }
    }

    // Function to hide specific invoice cards more robustly
    function hideInvoiceCards() {
        try {
            // Find all anchor tags that might be invoice cards
            const allLinks = document.querySelectorAll('a[href*="/my/invoices"]');

            allLinks.forEach(link => {
                // Get the text content
                const linkText = link.textContent || '';

                // Check if this is a "Your Invoices" card (not "Our Invoices")
                if (linkText.includes('Your Invoices') ||
                    linkText.includes('Your invoices') ||
                    linkText.includes('Follow, download or pay your invoices')) {

                    const card = link.closest('.o_portal_index_card');
                    if (card) {
                        card.style.display = 'none';
                        console.log('"Your Invoices" card hidden');
                    }
                }
            });
        } catch (error) {
            console.error('Error hiding invoice cards:', error);
        }
    }

    // Main function to run all hiding functions
    function hideAllUnwantedCards() {
        hidePortalCards();
        hideCardsByTitle();
        hideInvoiceCards();
    }

    // Run when DOM is loaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', hideAllUnwantedCards);
    } else {
        // DOM already loaded, run immediately
        hideAllUnwantedCards();
    }

    // Also run when new content is dynamically loaded (for SPA behavior)
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length) {
                // Check if any new nodes were added
                hideAllUnwantedCards();
            }
        });
    });

    // Start observing the document body for changes
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });

    // Optional: Run again after a short delay to catch any dynamically loaded content
    setTimeout(hideAllUnwantedCards, 1000);
    setTimeout(hideAllUnwantedCards, 3000);
})();