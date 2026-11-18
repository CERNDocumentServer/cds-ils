import { DOCUMENT_TYPES } from "@inveniosoftware/react-invenio-app-ils";

export const config = {
  APP: {
    LOGO_SRC: null,
    HOME_SEARCH_BAR_PLACEHOLDER:
      "Search for books, e-books, series, journals and standards.",
    STATIC_PAGES: [
      { name: "about", route: "/about", apiURL: "1" },
      { name: "terms", route: "/terms", apiURL: "2" },
      { name: "faq", route: "/faq", apiURL: "3" },
      { name: "contact", route: "/contact", apiURL: "4" },
      { name: "search-guide", route: "/guide/search", apiURL: "5" },
      { name: "privacy-policy", route: "/privacy-policy", apiURL: "6" },
    ],
    ENABLE_LOCAL_ACCOUNT_LOGIN: false,
    ENABLE_SELF_CHECKOUT: true,
    OAUTH_PROVIDERS: {
      github: {
        enabled: false,
      },
      cern: {
        enabled: true,
        label: "Sign in with CERN",
        name: "cern",
        url: "/api/oauth/login/cern_openid/",
        icon: "",
        semanticUiColor: "grey",
        className: "",
      },
    },
    EMAILS_PREFILL: {
      subjectPrefix: "CERN Library:",
      footer:
        "\n\nKind regards,\nCERN Library\nLocation: building 52/1-052 on the Meyrin campus\nOpening hours:\n- Library is accessible 24/7.\n- Library desk (loans, returns, enquiries) and Bookshop: Monday - Friday, 8:30 a.m. - 6 p.m.\nEmail: library.desk@cern.ch",
    },
    ENVIRONMENTS: [
      {
        name: "dev",
        display: {
          text: "Development environment",
          color: "blue",
          icon: "code",
        },
      },
      {
        name: "sandbox",
        display: {
          text: "Sandbox environment",
          color: "teal",
          icon: "camera",
        },
      },
      {
        name: "production",
        display: {
          roles: ["admin"],
          text: "Production environment",
          color: "red",
          icon: "warning",
        },
      },
    ],
  },
  CIRCULATION: {
    extensionsMaxCount: 10000, // should be infinite
    requestStartOffset: 2,
    requestDuration: 120,
    loanWillExpireDays: 3,
    deliveryMethods: {
      DELIVERY: {
        text: "To my office (free delivery service)",
      },
    },
  },
  VOCABULARIES: {
    documentRequests: {
      doc_req_type: "doc_req_type",
      doc_req_payment_method: "doc_req_payment_method",
      doc_req_medium: "doc_req_medium",
    },
    item: {
      identifier: {
        scheme: "item_identifier_scheme",
      },
    },
  },
  DOCUMENTS: {
    extensions: {
      label: "CERN",
      // fields shown in a section of their own in the document editor
      sections: [
        {
          id: "standard_review",
          label: "Standard review",
          hint: "Applicability, validity and review details of a standard",
          fields: [
            "standard_review_applicability",
            "standard_review_standard_validity",
            "standard_review_checkdate",
            "standard_review_comment",
            "standard_review_expert",
          ],
        },
      ],
      fields: {
        unit_accelerator: {
          label: "Accelerators",
          type: "string",
        },
        unit_experiment: {
          items: {
            label: "Experiment",
            type: "string",
          },
          label: "Experiments",
          type: "array",
        },
        unit_institution: {
          items: {
            label: "Institution",
            type: "string",
            widget: "vocabulary",
            vocabularyType: "document_institutions",
          },
          label: "Institutions",
          type: "array",
        },
        unit_project: {
          items: {
            label: "project",
            type: "string",
          },
          label: "Projects",
          type: "array",
        },
        unit_study: {
          items: {
            label: "Study",
            type: "string",
          },
          label: "Studies",
          type: "array",
        },
        standard_review_applicability: {
          items: {
            label: "Review applicability",
            type: "string",
            widget: "vocabulary",
            vocabularyType: "document_standard_reviews",
          },
          label: "Standard - Reviews applicability",
          type: "array",
        },
        standard_review_standard_validity: {
          label: "Standard - Review validity",
          type: "string",
        },
        standard_review_checkdate: {
          label: "Standard - Review check date",
          type: "date",
        },
        standard_review_comment: {
          label: "Standard - Review comment",
          type: "string",
        },
        standard_review_expert: {
          label: "Standard - Review expert",
          type: "string",
        },
      },
    },
    authors: {
      maxEditable: 30,
    },
    // MARC 21 equivalents of the fields of the document editor, shown with
    // the "MARC" toggle of the record bar. Schema key (without array indexes)
    // -> MARC tag. They are the ones of the CDS import rules
    // (cds_ils/importer/providers/cds/rules); a field without a rule (e.g.
    // curated, restricted, source) has no equivalent.
    editorMarc: {
      "title": "245__a",
      "document_type": "980__a, 960__a",
      "publication_year": "260__c",
      "edition": "250__a",
      "number_of_pages": "300__a",
      "physical_description": "300__a",
      "languages": "041__a",
      "tags": "980__a, 690C_a, 697C_a",
      "alternative_titles": "246__, 242__, 245__b",
      "alternative_titles.value": "246__a, 242__a, 245__b",
      "authors": "100__, 700__, 710__, 110__",
      "authors.full_name": "100__a, 700__a, 710__a, 110__a",
      "authors.roles": "100__e, 700__e",
      "authors.alternative_names": "100__q, 720__a",
      "authors.affiliations": "100__u, 700__u",
      "authors.affiliations.name": "100__u, 700__u",
      "other_authors": "100__/700__ e, u = et al.",
      "imprint": "260__",
      "imprint.place": "260__a",
      "imprint.publisher": "260__b",
      "imprint.date": "260__c",
      "imprint.reprint": "260__g",
      "publication_info": "773__",
      "publication_info.journal_title": "773__p",
      "publication_info.journal_volume": "773__v",
      "publication_info.journal_issue": "773__n",
      "publication_info.pages": "773__c",
      "publication_info.year": "773__y",
      "publication_info.note": "773__o, 773__x",
      "conference_info": "111__, 711__",
      "conference_info.title": "111__a",
      "conference_info.place": "111__c",
      "conference_info.country": "111__w",
      "conference_info.series": "111__n",
      "conference_info.acronym": "111__x",
      "conference_info.dates": "111__9, 111__z",
      "conference_info.identifiers": "111__g, 111__i",
      "identifiers": "020__, 021__, 0247_, 037__, 088__",
      "identifiers.value": "021__a, 0247_a",
      "identifiers.material": "0247_q",
      "alternative_identifiers": "0247_, 035__, 036__",
      "alternative_identifiers.value": "035__a, 036__a",
      "urls": "8564_",
      "urls.value": "8564_u",
      "urls.description": "8564_y",
      "abstract": "520__a",
      "alternative_abstracts": "520__a",
      "table_of_content": "505__a, 505__t",
      "subjects": "050__, 080__, 082__, 037__",
      "subjects.value": "050__a, 080__a, 082__a",
      "keywords": "6531_",
      "keywords.value": "6531_a",
      "keywords.source": "6531_9, 6531_g",
      "copyrights": "542__",
      "copyrights.holder": "542__d",
      "copyrights.statement": "542__f",
      "copyrights.year": "542__g",
      "copyrights.url": "542__u",
      "copyrights.material": "542__3",
      "licenses": "540__",
      "licenses.license.id": "540__a",
      "licenses.internal_notes": "540__g",
      "licenses.material": "540__3",
      "note": "500__a",
      "internal_notes": "595__",
      "internal_notes.value": "595__a",
      "extensions.unit_accelerator": "693__a",
      "extensions.unit_experiment": "693__e",
      "extensions.unit_project": "693__p",
      "extensions.standard_review_applicability": "925__i",
      "extensions.standard_review_standard_validity": "925__v",
      "extensions.standard_review_expert": "925__p",
      "extensions.standard_review_checkdate": "925__z",
    },
    types: [
      ...DOCUMENT_TYPES,
      {
        value: "THESIS",
        text: "Thesis",
        label: "Thesis",
        order: DOCUMENT_TYPES.length + 1,
      },
    ],
  },
  ILL_BORROWING_REQUESTS: {
    defaultType: "PHYSICAL_COPY",
    fieldOverrides: {
      due_date: "Returned date",
    },
    search: {
      sort: [
        {
          order: 1,
          sortBy: "created",
          sortOrder: "desc",
          text: "Recently added",
        },
        {
          order: 2,
          sortBy: "bestmatch",
          sortOrder: "asc",
          text: "Most relevant",
        },
        {
          order: 3,
          sortBy: "request_date",
          sortOrder: "desc",
          text: "Request date",
        },
        {
          order: 4,
          sortBy: "expected_delivery_date",
          sortOrder: "desc",
          text: "Expected delivery date",
        },
        {
          order: 5,
          sortBy: "due_date",
          sortOrder: "desc",
          text: "Returned date",
        },
      ],
    },
  },
  PATRONS: {
    customFields: {
      personID: {
        field: "person_id",
      },
    },
    phonebookURLPrefix: "https://phonebook.cern.ch/search?q=",
  },
  ITEMS: {
    identifiersToDisplay: ["CALL_NUMBER"],
    editorSchema: {
      required: [
        "internal_location_pid",
        "barcode",
        "status",
        "document_pid",
        "circulation_restriction",
        "medium",
        "identifiers",
      ],
    },
    editorUiSchema: {
      shelf: {
        "ui:widget": "vocabularySearch",
        "ui:options": {
          size: 125, // Make sure to update size when adding new shelfs
          vocabularyType: "shelf_number",
        },
      },
    },
    mediums: [
      {
        value: "NOT_SPECIFIED",
        text: "Not specified",
        label: "Not specified",
        order: 1,
      },
      { value: "PAPER", text: "Paper", label: "Paper", order: 2 },
      { value: "CDROM", text: "CD-ROM", label: "CD-ROM", order: 3 },
      { value: "DVD", text: "DVD", label: "DVD", order: 4 },
      { value: "VHS", text: "VHS", label: "VHS", order: 5 },
      {
        value: "PAPERBACK",
        text: "Paperback",
        label: "Paperback",
        order: 6,
      },
      {
        value: "HARDCOVER",
        text: "Hardcover",
        label: "Hardcover",
        order: 7,
      },
      { value: "AUDIO_CD", text: "Audio CD", label: "Audio CD", order: 8 },
    ],
  },
  IMPORTER: {
    providers: [
      { key: "springer", text: "Springer", value: "springer" },
      { key: "ebl", text: "EbookCentral (EBL)", value: "ebl" },
      { key: "safari", text: "O'reilly (Safari)", value: "safari" },
      { key: "snv", text: "SNV Standards", value: "snv" },
      { key: "gobi", text: "GOBI", value: "gobi" },
    ],
    modes: [
      { key: "create", text: "Import", value: "IMPORT" },
      { key: "delete", text: "Delete", value: "DELETE" },
    ],
    fetchTaskStatusIntervalSecs: 5000,
  },
  ACQ_ORDERS: {
    editorSchema: {
      definitions: {
        "order-line": {
          properties: {
            inter_departmental_transaction_id: {
              title: "ID of inter-departmental transaction (TID)",
              type: "string",
            },
          },
        },
        "payment": {
          properties: {
            internal_purchase_requisition_id: {
              title: "Internal purchase requisition ID (DAI)",
              type: "string",
            },
          },
        },
      },
    },
  },
};
